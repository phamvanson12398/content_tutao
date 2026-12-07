"""Tạo giọng đọc cho một ngôn ngữ: từ mô tả (không cần file) hoặc từ một file giọng mẫu.

Ví dụ:
  python scripts/make_voice.py --lang ko --voice ko_ba --design "female, elderly, low pitch"
  python scripts/make_voice.py --lang ko --voice ko_nam --ref mau_ko.wav --ref-text "안녕하세요 ..."
  python scripts/make_voice.py --lang vi --voice vi_nu --ref mau_vi.wav

Giọng mẫu: 10-20 giây, một người nói rõ ràng, không nhạc nền, nói ĐÚNG ngôn ngữ đó.
Chỉ dùng giọng của bạn hoặc của người đã đồng ý cho nhân bản giọng.
--ref-text là lời trong file mẫu; bỏ trống thì OmniVoice tự nghe bằng Whisper.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shortsforge.config import load_settings  # noqa: E402
from shortsforge.lang import load_lang  # noqa: E402
import shortsforge.tts as tts  # noqa: E402
from shortsforge.tts import OmniVoiceEngine, preview_voice  # noqa: E402
from shortsforge.voices import create_designed_voice, create_voice  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lang", required=True)
    p.add_argument("--voice", required=True, help="id giọng khai báo trong languages/<lang>.yaml")
    p.add_argument("--design", default=None, help='mô tả giọng, ví dụ "male, middle-aged, low pitch"')
    p.add_argument("--label", default=None, help="tên hiển thị (khi thêm giọng mới)")
    p.add_argument("--ref", default=None, help="file giọng mẫu .wav/.mp3 (khi không dùng --design)")
    p.add_argument("--ref-text", default=None, help="lời trong file mẫu (tuỳ chọn)")
    args = p.parse_args()

    if not args.design and not args.ref:
        p.error("cần --design hoặc --ref")
    settings = load_settings()
    tts._ENGINE = OmniVoiceEngine(settings)  # dùng chung model đã nạp cho bước nghe thử
    label = args.label or args.voice
    if args.design:
        out = create_designed_voice(args.lang, args.voice, label, args.design, settings)
    else:
        out = create_voice(args.lang, args.voice, label, Path(args.ref), args.ref_text, settings)
    lang = load_lang(args.lang)
    print(f"Đã tạo giọng: {out}")
    sample = out.with_suffix(".sample.wav")
    preview_voice(lang, args.voice, settings, sample)
    print(f"Nghe thử: {sample}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
