#include "session/zenz_live_corrector.h"

#include <algorithm>
#include <cstdint>
#include <mutex>
#include <optional>
#include <string>
#include <utility>

#include "absl/log/log.h"
#include "absl/time/clock.h"
#include "absl/time/time.h"
#include "session/zenz_prompt_builder.h"
#include "session/zenz_repeated_reading.h"

namespace mozc {
namespace session {

ZenzLiveCorrector::ZenzLiveCorrector(std::unique_ptr<ZenzClient> client)
    : client_(std::move(client)) {}

ZenzLiveCorrector::~ZenzLiveCorrector() {
  Stop();
}

void ZenzLiveCorrector::Start() {
  std::lock_guard<std::mutex> lock(mu_);
  if (started_) {
    return;
  }
  stop_ = false;
  if (client_) {
    client_->ResetStop();
  }
  started_ = true;
  worker_ = std::thread(&ZenzLiveCorrector::WorkerLoop, this);
}

void ZenzLiveCorrector::Stop() {
  {
    std::lock_guard<std::mutex> lock(mu_);
    if (!started_) {
      return;
    }
    stop_ = true;
    if (client_) {
      client_->RequestStop();
    }
    latest_request_.reset();
    ahead_request_.reset();
    latest_result_.reset();
    unchecked_result_.reset();
  }
  cv_.notify_all();

  if (worker_.joinable()) {
    worker_.join();
  }

  std::lock_guard<std::mutex> lock(mu_);
  started_ = false;
}

void ZenzLiveCorrector::Submit(ZenzLiveRequest request) {
  Start();

  {
    std::lock_guard<std::mutex> lock(mu_);
    ++request_epoch_;
    // Wake a superseded in-flight Convert(). There is only one worker;
    // ResetCancel() is performed when that worker dequeues the next request.
    if (client_) {
      client_->RequestCancel();
    }
    latest_request_ = std::move(request);
    latest_result_.reset();
    unchecked_result_.reset();
  }
  cv_.notify_one();
}

void ZenzLiveCorrector::SubmitAhead(ZenzLiveRequest request) {
  Start();
  {
    std::lock_guard<std::mutex> lock(mu_);
    ahead_request_ = std::move(request);
  }
  cv_.notify_one();
}

void ZenzLiveCorrector::CancelPending() {
  std::lock_guard<std::mutex> lock(mu_);
  ++request_epoch_;
  if (client_ && !reading_ahead_) {
    client_->RequestCancel();
  }
  latest_request_.reset();
  latest_result_.reset();
  unchecked_result_.reset();
}

std::optional<ZenzLiveResponse> ZenzLiveCorrector::WaitResult(
    uint32_t generation, absl::Duration timeout) {
  std::unique_lock<std::mutex> lock(mu_);
  const auto is_for = [&](const std::optional<ZenzLiveResponse>& result) {
    return result.has_value() && result->generation == generation;
  };
  const absl::Time deadline = absl::Now() + timeout;
  result_cv_.wait_for(lock, absl::ToChronoMilliseconds(timeout), [&] {
    return stop_ || is_for(latest_result_) || is_for(unchecked_result_);
  });
  if (!stop_ && !is_for(latest_result_) && is_for(unchecked_result_)) {
    const absl::Duration rest =
        std::clamp(deadline - absl::Now(), absl::ZeroDuration(), kRecheckWait);
    result_cv_.wait_for(lock, absl::ToChronoMilliseconds(rest), [&] {
      return stop_ || is_for(latest_result_) || !is_for(unchecked_result_);
    });
    if (!stop_ && !is_for(latest_result_) && is_for(unchecked_result_)) {
      latest_result_ = std::move(unchecked_result_);
      // Nobody waits for the rest of the check.
      ++request_epoch_;
      if (client_) client_->RequestCancel();
    }
  }
  if (!latest_result_.has_value() ||
      latest_result_->generation != generation) {
    // Nobody waits for it any more.
    ++request_epoch_;
    if (client_) client_->RequestCancel();
    latest_request_.reset();
    latest_result_.reset();
    unchecked_result_.reset();
    return std::nullopt;
  }
  std::optional<ZenzLiveResponse> result = std::move(latest_result_);
  latest_result_.reset();
  unchecked_result_.reset();
  return result;
}

std::optional<ZenzLiveResponse> ZenzLiveCorrector::TakeResult(
    uint32_t generation) {
  std::lock_guard<std::mutex> lock(mu_);
  if (!latest_result_.has_value()) {
    return std::nullopt;
  }
  if (latest_result_->generation != generation) {
    latest_result_.reset();
    unchecked_result_.reset();
    return std::nullopt;
  }

  std::optional<ZenzLiveResponse> result = std::move(latest_result_);
  latest_result_.reset();
  unchecked_result_.reset();
  return result;
}

void ZenzLiveCorrector::Recheck(const ZenzLiveRequest& request,
                                uint64_t request_epoch,
                                ZenzLiveResponse* response) {
  response->value = RecheckRepeatedReading(
      request.recheck_segments, response->value,
      [&](const std::string& reading,
          const std::string& so_far) -> std::optional<std::string> {
        for (const auto& [asked, answer] : short_answers_) {
          if (asked == reading) {
            return answer;
          }
        }
        {
          std::lock_guard<std::mutex> lock(mu_);
          if (stop_ || request_epoch != request_epoch_) {
            return std::nullopt;
          }
          unchecked_result_ = *response;
          unchecked_result_->value = so_far;
        }
        result_cv_.notify_all();
        ZenzLiveRequest question = request;
        question.key = reading;
        question.left_context.clear();
        question.mozc_value.clear();
        const ZenzPromptBuilder builder;
        question.reading_katakana = builder.HiraganaToKatakana(reading);
        question.prompt = builder.Build(reading, ZenzPromptOptions());
        ZenzLiveResponse answer = client_->Convert(question);
        if (!answer.ok) {
          return std::nullopt;
        }
        short_answers_.emplace_front(reading, answer.value);
        if (short_answers_.size() > kMaxShortAnswers) {
          short_answers_.pop_back();
        }
        return std::move(answer.value);
      });
}

void ZenzLiveCorrector::WorkerLoop() {
  while (true) {
    std::optional<ZenzLiveRequest> request;
    uint64_t request_epoch = 0;
    bool ahead = false;

    {
      std::unique_lock<std::mutex> lock(mu_);
      cv_.wait(lock, [this] {
        return stop_ || latest_request_.has_value() ||
               ahead_request_.has_value();
      });

      if (stop_) {
        return;
      }

      request_epoch = request_epoch_;
      // Serialize ResetCancel() with Submit()/CancelPending() under mu_;
      // otherwise a new request could clear an in-flight cancellation.
      if (client_) {
        client_->ResetCancel();
      }
      // What someone waits for comes first.
      ahead = !latest_request_.has_value();
      reading_ahead_ = ahead;
      request = std::move(ahead ? ahead_request_ : latest_request_);
      latest_request_.reset();
      ahead_request_.reset();
    }

    if (!request.has_value()) {
      continue;
    }

    ZenzLiveResponse response;
    response.generation = request->generation;
    response.key = request->key;

    if (!client_ || !client_->IsAvailable()) {
      response.ok = false;
      response.debug = "zenz_client_unavailable";
    } else {
      response = client_->Convert(*request);
      if (!ahead && response.ok && !request->recheck_segments.empty()) {
        Recheck(*request, request_epoch, &response);
      }
    }

    {
      std::lock_guard<std::mutex> lock(mu_);

      // A cancellation or superseding submission must invalidate the result
      // even when an in-flight Convert() eventually returns. Generation alone
      // is insufficient here because a client may reuse it in a later submit.
      reading_ahead_ = false;
      if (!stop_ && !ahead && request_epoch == request_epoch_) {
        latest_result_ = std::move(response);
        unchecked_result_.reset();
      }
    }
    result_cv_.notify_all();
  }
}

}  // namespace session
}  // namespace mozc
