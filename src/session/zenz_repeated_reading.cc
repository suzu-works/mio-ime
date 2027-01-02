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

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "absl/strings/match.h"
#include "absl/strings/str_join.h"
#include "absl/strings/string_view.h"
#include "base/util.h"
#include "session/zenz_segment_projection.h"

namespace mozc::session {
namespace {

// A kanji reads at most this many kana (志 こころざし, 承 うけたまわ).
constexpr size_t kMaxKanaOfOneLetter = 5;
// Each question takes some ten milliseconds.
constexpr size_t kMaxQuestions = 3;

char32_t ToHiragana(char32_t c) {
  return (0x30A1 <= c && c <= 0x30F6) ? c - 0x60 : c;
}

bool IsKana(char32_t c) {
  c = ToHiragana(c);
  return (0x3041 <= c && c <= 0x3096) || c == 0x30FC;
}

bool IsKanji(char32_t c) {
  return (0x4E00 <= c && c <= 0x9FFF) || (0x3400 <= c && c <= 0x4DBF) ||
         c == 0x3005;
}

std::u32string LeadingKanji(const std::u32string& s) {
  size_t n = 0;
  while (n < s.size() && IsKanji(s[n])) {
    ++n;
  }
  return s.substr(0, n);
}

struct Piece {
  std::string key;
  std::string mozc;
  std::string zenz;
  std::u32string key32;
  std::u32string mozc_kanji;
  std::u32string zenz_kanji;
};

// 席を, 公園で, 暑い and 新しい belong to what follows; 刈った and 飼ったのは to
// what comes before.
bool BelongsToNext(const Piece& piece) {
  const std::u32string value = Util::Utf8ToUtf32(piece.zenz);
  const std::u32string rest = value.substr(piece.zenz_kanji.size());
  if (rest.empty() || rest.size() > 2) {
    return rest.empty();
  }
  static constexpr char32_t kNext[] = U"をがにでのはもとへやいなく";
  return std::all_of(rest.begin(), rest.end(), [](char32_t c) {
    return std::u32string_view(kNext).find(c) != std::u32string_view::npos;
  });
}

bool SameStartOfReading(const Piece& a, const Piece& b) {
  return !a.key32.empty() && !b.key32.empty() && a.key32[0] == b.key32[0];
}

}  // namespace

std::vector<std::string> SplitValueByReading(
    const std::vector<std::string>& keys, absl::string_view value) {
  std::u32string key;
  std::vector<size_t> borders;
  for (const std::string& k : keys) {
    key += Util::Utf8ToUtf32(k);
    borders.push_back(key.size());
  }
  const std::u32string text = Util::Utf8ToUtf32(value);
  const size_t n = key.size();
  const size_t m = text.size();
  if (n == 0 || m == 0) {
    return {};
  }
  const auto at = [m](size_t i, size_t j) { return i * (m + 1) + j; };
  const auto fits = [&](size_t i, size_t len, size_t j) {
    if (i + len > n) {
      return false;
    }
    if (IsKana(text[j]) || !IsKanji(text[j])) {
      if (len == 1 && ToHiragana(key[i]) == ToHiragana(text[j])) {
        return true;
      }
      return !IsKana(text[j]);
    }
    return true;
  };
  // reached[i][j]: the first i kana can be the first j letters; left[i][j]:
  // the rest can be the rest.
  std::vector<uint8_t> reached((n + 1) * (m + 1), 0);
  std::vector<uint8_t> left((n + 1) * (m + 1), 0);
  reached[at(0, 0)] = 1;
  for (size_t j = 0; j < m; ++j) {
    for (size_t i = 0; i <= n; ++i) {
      for (size_t len = 1; reached[at(i, j)] && len <= kMaxKanaOfOneLetter;
           ++len) {
        if (fits(i, len, j)) {
          reached[at(i + len, j + 1)] = 1;
        }
      }
    }
  }
  left[at(n, m)] = 1;
  for (size_t j = m; j-- > 0;) {
    for (size_t i = 0; i <= n; ++i) {
      for (size_t len = 1; len <= kMaxKanaOfOneLetter; ++len) {
        if (fits(i, len, j) && left[at(i + len, j + 1)]) {
          left[at(i, j)] = 1;
          break;
        }
      }
    }
  }
  std::vector<std::string> result;
  size_t begin = 0;
  for (const size_t border : borders) {
    size_t end = 0;
    int found = 0;
    for (size_t j = 1; j <= m; ++j) {
      if (reached[at(border, j)] && left[at(border, j)]) {
        end = j;
        ++found;
      }
    }
    if (found != 1 || end <= begin) {
      return {};
    }
    result.push_back(Util::Utf32ToUtf8(text.substr(begin, end - begin)));
    begin = end;
  }
  return result;
}

std::string RecheckRepeatedReading(
    const std::vector<ZenzBaselineSegment>& segments, absl::string_view value,
    const std::function<std::optional<std::string>(
        const std::string& reading, const std::string& so_far)>& ask) {
  const std::string unchanged(value);
  if (segments.size() < 3) {
    return unchanged;
  }
  std::vector<std::string> keys;
  for (const ZenzBaselineSegment& segment : segments) {
    keys.push_back(segment.key);
  }
  const std::vector<std::string> values = SplitValueByReading(keys, value);
  if (values.size() != segments.size()) {
    return unchanged;
  }
  std::vector<Piece> pieces;
  for (size_t i = 0; i < segments.size(); ++i) {
    pieces.push_back({segments[i].key, segments[i].value, values[i],
                      Util::Utf8ToUtf32(segments[i].key),
                      LeadingKanji(Util::Utf8ToUtf32(segments[i].value)),
                      LeadingKanji(Util::Utf8ToUtf32(values[i]))});
  }

  // A later place repeats what is already written: it is the likely slip and
  // comes first. 犬も飼った after 猫を飼って means the same word again.
  struct Place {
    size_t index;
    bool likely_slip;
  };
  std::vector<Place> places;
  for (size_t i = 0; i < pieces.size(); ++i) {
    const Piece& piece = pieces[i];
    if (piece.zenz_kanji.empty() || piece.mozc_kanji.empty() ||
        piece.zenz_kanji == piece.mozc_kanji) {
      continue;
    }
    const auto same = [&](const Piece& other) {
      return other.zenz_kanji == piece.zenz_kanji &&
             SameStartOfReading(other, piece);
    };
    const bool earlier =
        std::any_of(pieces.begin(), pieces.begin() + i, same);
    if (!earlier && std::none_of(pieces.begin() + i + 1, pieces.end(), same)) {
      continue;
    }
    places.push_back(
        {i, earlier && !absl::EndsWith(pieces[i - 1].key, "も")});
  }
  std::stable_partition(places.begin(), places.end(),
                        [](const Place& place) { return place.likely_slip; });
  if (places.size() > kMaxQuestions) {
    places.resize(kMaxQuestions);
  }

  std::vector<std::string> so_far = values;
  for (const Place& place : places) {
    if (place.likely_slip) {
      so_far[place.index] = pieces[place.index].mozc;
    }
  }
  for (const Place& place : places) {
    const size_t i = place.index;
    const Piece& piece = pieces[i];
    const bool next =
        i == 0 || (BelongsToNext(piece) && i + 1 < pieces.size());
    const size_t first = next ? i : i - 1;
    const std::vector<std::string> short_keys = {pieces[first].key,
                                                 pieces[first + 1].key};
    const std::optional<std::string> answer =
        ask(short_keys[0] + short_keys[1], absl::StrJoin(so_far, ""));
    if (!answer.has_value()) {
      break;
    }
    const std::vector<std::string> split =
        SplitValueByReading(short_keys, *answer);
    so_far[i] = values[i];
    if (split.size() == 2 &&
        LeadingKanji(Util::Utf8ToUtf32(split[i - first])) ==
            piece.mozc_kanji) {
      so_far[i] = split[i - first];
    }
  }
  return absl::StrJoin(so_far, "");
}

}  // namespace mozc::session
