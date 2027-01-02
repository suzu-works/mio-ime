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

#ifndef MOZC_SESSION_ZENZ_REPEATED_READING_H_
#define MOZC_SESSION_ZENZ_REPEATED_READING_H_

#include <functional>
#include <optional>
#include <string>
#include <vector>

#include "absl/strings/string_view.h"
#include "session/zenz_segment_projection.h"

namespace mozc::session {

// The model repeats itself: in くさをかったあとにねこをかった it writes 刈った for
// the second かった too, because it has just written 刈った. Asked for ねこをかった
// alone it says 飼った.
//
// Where the model wrote the same kanji twice for the same reading and the
// dictionary disagrees at one of them, that place is asked again in a short
// piece. Only when the short answer and the dictionary agree is the place
// changed. Without such a place nothing is asked. Returns the value to use.
//
// `ask(reading, so_far)` answers a reading (nullopt = no answer, stop).
// `so_far` is what to use when there is no time for the answer: the places not
// asked yet that only repeat an earlier kanji have the word of the dictionary.
std::string RecheckRepeatedReading(
    const std::vector<ZenzBaselineSegment>& segments, absl::string_view value,
    const std::function<std::optional<std::string>(
        const std::string& reading, const std::string& so_far)>& ask);

// Cuts `value` at the borders of `keys` with the kana in it as the guide.
// Empty when a border is not clear.
std::vector<std::string> SplitValueByReading(
    const std::vector<std::string>& keys, absl::string_view value);

}  // namespace mozc::session

#endif  // MOZC_SESSION_ZENZ_REPEATED_READING_H_
