// Copyright 2010-2021, Google Inc.
// All rights reserved.
//
// Redistribution and use in source and binary forms, with or without
// modification, are permitted provided that the following conditions are
// met:
//
//     * Redistributions of source code must retain the above copyright
// notice, this list of conditions and the following disclaimer.
//     * Redistributions in binary form must reproduce the above
// copyright notice, this list of conditions and the following disclaimer
// in the documentation and/or other materials provided with the
// distribution.
//     * Neither the name of Google Inc. nor the names of its
// contributors may be used to endorse or promote products derived from
// this software without specific prior written permission.
//
// THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
// "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
// LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
// A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
// OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
// SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
// LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
// DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
// THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
// (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
// OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

#include "session/zenz_repeated_reading.h"

#include <map>
#include <optional>
#include <string>
#include <vector>

#include "session/zenz_segment_projection.h"
#include "testing/gunit.h"

namespace mozc::session {
namespace {

using Segments = std::vector<ZenzBaselineSegment>;

struct Asked {
  std::map<std::string, std::string> answers;
  std::vector<std::string> questions;
  std::vector<std::string> so_far;

  std::string Run(const Segments& segments, const std::string& value) {
    return RecheckRepeatedReading(
        segments, value,
        [this](const std::string& key,
               const std::string& value) -> std::optional<std::string> {
          questions.push_back(key);
          so_far.push_back(value);
          const auto it = answers.find(key);
          if (it == answers.end()) {
            return std::nullopt;
          }
          return it->second;
        });
  }
};

TEST(ZenzRepeatedReadingTest, SplitsAtTheBordersOfTheReading) {
  EXPECT_EQ(SplitValueByReading({"くさを", "かった", "あとに", "ねこを"},
                                "草を刈った後に猫を"),
            (std::vector<std::string>{"草を", "刈った", "後に", "猫を"}));
  EXPECT_EQ(SplitValueByReading({"しゃいんを", "かう"}, "シャインを買う"),
            (std::vector<std::string>{"シャインを", "買う"}));
  // 今日明日: no kana says where きょう ends.
  EXPECT_TRUE(SplitValueByReading({"きょう", "あした"}, "今日明日").empty());
  // Not the reading at all.
  EXPECT_TRUE(SplitValueByReading({"ねこを", "かう"}, "犬が来る").empty());
  EXPECT_TRUE(SplitValueByReading({}, "犬").empty());
  EXPECT_TRUE(SplitValueByReading({"いぬ"}, "").empty());
}

TEST(ZenzRepeatedReadingTest, TheSecondHomophoneIsAskedAlone) {
  Asked asked;
  asked.answers = {{"くさをかった", "草を刈った"},
                   {"ねこをかったのは", "猫を飼ったのは"},
                   {"えさをかったからだ", "餌を買ったからだ"}};
  EXPECT_EQ(asked.Run({{"くさを", "草を"},
                       {"かった", "買った"},
                       {"あとに", "あとに"},
                       {"ねこを", "猫を"},
                       {"かったのは", "飼ったのは"},
                       {"ねこの", "猫の"},
                       {"えさを", "餌を"},
                       {"かったからだ", "買ったからだ"}},
                      "草を刈った後に猫を刈ったのは猫の餌を刈ったからだ"),
            "草を刈った後に猫を飼ったのは猫の餌を買ったからだ");
  // What only repeats comes first; without time the dictionary has the word.
  EXPECT_EQ(asked.questions,
            (std::vector<std::string>{"ねこをかったのは", "えさをかったからだ",
                                      "くさをかった"}));
  EXPECT_EQ(asked.so_far[0],
            "草を刈った後に猫を飼ったのは猫の餌を買ったからだ");
}

TEST(ZenzRepeatedReadingTest, ANounIsAskedWithWhatFollows) {
  Asked asked;
  asked.answers = {{"せきをした", "咳をした"}};
  EXPECT_EQ(asked.Run({{"せきを", "席を"},
                       {"たって", "立って"},
                       {"せきを", "咳を"},
                       {"した", "した"}},
                      "席を立って席をした"),
            "席を立って咳をした");
}

TEST(ZenzRepeatedReadingTest, NothingIsAskedWithoutAReason) {
  Asked asked;
  // The dictionary agrees with both.
  const Segments early = {{"はやく", "早く"},
                          {"おきて", "起きて"},
                          {"はやく", "早く"},
                          {"ねた", "寝た"}};
  EXPECT_EQ(asked.Run(early, "早く起きて早く寝た"), "早く起きて早く寝た");
  // They differ, but nothing is written twice.
  const Segments cat = {{"くさを", "草を"},
                        {"かった", "買った"},
                        {"ひとが", "人が"},
                        {"きた", "来た"}};
  EXPECT_EQ(asked.Run(cat, "草を刈った人が来た"), "草を刈った人が来た");
  EXPECT_TRUE(asked.questions.empty());
}

TEST(ZenzRepeatedReadingTest, AnAnswerTheDictionaryDoesNotShareChangesNothing) {
  const Segments grass = {{"くさを", "草を"},
                          {"かって", "買って"},
                          {"しばも", "芝も"},
                          {"かった", "買った"}};
  Asked asked;
  asked.answers = {{"くさをかって", "草を刈って"}, {"しばもかった", "芝も勝った"}};
  EXPECT_EQ(asked.Run(grass, "草を刈って芝も刈った"), "草を刈って芝も刈った");
  EXPECT_EQ(asked.questions.size(), 2);
  // No answer: nothing more is asked.
  Asked silent;
  EXPECT_EQ(silent.Run(grass, "草を刈って芝も刈った"), "草を刈って芝も刈った");
  EXPECT_EQ(silent.questions.size(), 1);
  EXPECT_EQ(silent.so_far[0], "草を刈って芝も刈った");
}

}  // namespace
}  // namespace mozc::session
