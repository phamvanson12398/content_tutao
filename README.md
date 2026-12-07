# ShortsForge

Thả clip vào, chọn ngôn ngữ, nhận về **video Shorts dọc hoàn chỉnh có lời đọc**, theo phong cách
video tổng hợp camera hành trình mẫu: video nằm giữa màn hình, tiêu đề đỏ/vàng bám phía trên,
5 kiểu phụ đề, vòng tròn, zoom, làm mờ mặt và biển số.

- **agy CLI** (Antigravity) xem clip, phân tích và viết **kế hoạch dựng** (`edit_plan.json`): đoạn cắt,
  tiêu đề, lời dẫn, **chỗ dừng hình để phân tích**, chỗ khoanh / mũi tên / zoom, ô chat, bong bóng thoại,
  meme, vùng làm mờ.
- **Code Python** tự **vẽ video** theo kế hoạch đó, đúng phong cách mẫu, và bắt buộc mỗi câu chuyện có
  đủ phân tích, meme và ô chat (thiếu thì gửi agy làm lại).
- **OmniVoice** (mã nguồn mở, chạy trên card NVIDIA của bạn) đọc lời bằng ngôn ngữ đã chọn.
- **Code Python** kiểm tra kết quả của agy, ghép lời đọc, hạ tiếng gốc khi có lời đọc, chuẩn hoá âm lượng.

```
1 Giao diện → 2 agy xem, phân tích → 3 agy viết kế hoạch dựng → 4 code dựng hình (phân tích, meme, ô chat)
→ 5 OmniVoice đọc → 6 Ghép tiếng → 7 agy kiểm tra (sửa tối đa 2 vòng) → 8 MP4 + ảnh bìa + caption
```

## Chạy trên Windows (card NVIDIA): chỉ cần một file

Bấm đúp **`ShortsForge.bat`**. Lần đầu nó tự cài mọi thứ, mất khoảng 10–20 phút, rồi mở giao diện.
Các lần sau nó mở thẳng giao diện.

| Bước | Việc file .bat làm |
|---|---|
| 1 | Cài **Python 3.11** bằng winget nếu chưa có |
| 2 | Cài **ffmpeg** bằng winget nếu chưa có |
| 3 | Cài **agy** (Antigravity CLI) bằng lệnh cài chính thức của Google, dự phòng bằng winget |
| 4 | Mở cửa sổ **đăng nhập agy** (chỉ lần đầu): đăng nhập Google, đóng cửa sổ đó, bấm phím bất kỳ để tiếp tục |
| 5 | Tạo `.venv`, cài **PyTorch bản CUDA hợp với card** (GTX 10xx như 1080 Ti dùng CUDA 12.6, RTX 20xx trở lên dùng 12.8), OmniVoice, Gradio |
| 6 | Tải font |
| 7 | Mở giao diện tại `http://127.0.0.1:7860` |

Cần Windows 10/11 có **winget** (có sẵn trong *App Installer* của Microsoft Store), mạng internet,
và driver NVIDIA mới. Nếu một bước báo **[LOI]**, làm theo dòng hướng dẫn hiện ra rồi bấm đúp lại file .bat.
Muốn đăng nhập agy lại thì xoá file `.agy_login_ok` rồi chạy lại.

## Dùng

**Giọng đọc:** mặc định là **Tự động**: agy xem video rồi tự viết **mô tả giọng** hợp nội dung
(ví dụ video kịch tính thì `male, middle-aged, low pitch`, video hài thì `female, young adult, moderate pitch`).
Giọng AI chọn hiện ở trạm 3. Làm xong video, bấm *Nghe thử* để nghe lại giọng đó.
Luật chọn giọng nằm ở `STYLE.md` mục 8, sửa được.

Muốn tự chọn thì mỗi ngôn ngữ cũng có sẵn giọng **Nam** và **Nữ** tạo từ **mô tả giọng** của OmniVoice,
nên không cần file giọng mẫu. Lần đầu dùng một giọng (bấm *Nghe thử* hoặc làm video), tool đọc câu mẫu
theo mô tả rồi **khoá giọng đó lại** (file `voices/<lang>/*.pt`), để mọi câu trong video cùng một người đọc.

Muốn thêm giọng khác, vào tab **Tạo giọng đọc**:
- **Từ mô tả**: chọn giới tính, tuổi, cao độ, thì thầm, giọng vùng (tiếng Anh). Chưa ưng thì bấm
  **Tạo giọng** lại. Mỗi lần có thể ra một người hơi khác.
- **Từ file giọng mẫu**: 10–20 giây giọng người bản xứ đọc rõ, không nhạc nền. Chỉ dùng giọng của bạn
  hoặc của người đã đồng ý cho nhân bản giọng.

Cũng có thể sửa thẳng `design` trong `languages/<lang>.yaml`, ví dụ `design: "male, elderly, very low pitch"`.
Đổi mô tả thì giọng được tạo lại ở lần dùng tiếp theo.

**Làm video** ở tab **Làm video**:
1. Kéo thả một hoặc nhiều clip.
2. Chọn **ngôn ngữ video** (Tiếng Việt, 한국어, English, 日本語, 中文). **Giọng đọc** để *Tự động* hoặc chọn giọng có sẵn.
3. **Thời lượng**: để *Tự động* thì agy tự quyết theo nội dung, hoặc chọn mức tối đa.
4. Bấm **Tạo video**. Theo dõi 8 trạm. Xem output của agy trong *Nhật ký agy*.
5. Xong thì xem video, tải MP4, ảnh bìa, caption.
6. Muốn sửa lời đọc: mở *Lời đọc*, sửa chữ hoặc thời gian, rồi bấm **Lưu, đọc lại câu đã sửa và ghép lại**.
   Chỉ các câu đã sửa được đọc lại.

Chạy không cần giao diện:

```bash
.venv\Scripts\python cli.py run clip1.mp4 clip2.mp4 --lang ko
```

```bash
.venv\Scripts\python cli.py run input\*.mp4 --lang vi --voice vi_nu --max-sec 90 --bgm assets\bgm\nhac.mp3
```

Kiểm tra máy đã cài đủ chưa: `.venv\Scripts\python cli.py check`.

Mỗi lần làm video là một thư mục trong `jobs/` (clip, `TASK.md` gửi agy, kết quả trong `out/`, nhật ký trong `logs/`).

## Meme riêng của kênh

Có sẵn khoảng 30 sticker meme động (emoji động Noto của Google, giấy phép Apache 2.0, tự tải lần đầu dùng).
Muốn thêm meme của bạn: chép ảnh `.png`, `.gif`, `.webp`, `.jpg` vào `assets/memes/`. Tên file là id meme.
Ghi mô tả để agy biết khi nào dùng trong `assets/memes/memes.yaml`, ví dụ:

```yaml
meo_cuoi: "mèo cười lăn lộn, dùng khi tình huống hài"
```

Chỉ dùng ảnh bạn có quyền sử dụng.

## Sửa tay kế hoạch dựng

Mỗi job có `jobs/<job>/out/edit_plan.json` (giải thích trong `STYLE.md`). Sửa toạ độ, mốc giây, chữ, meme rồi chạy:

```bash
.venv\Scripts\python cli.py rerender jobs\<job>
```

## Chỉnh phong cách

- **`STYLE.md`**: luật dựng rút ra từ video mẫu (khuôn hình, chữ, ô chat, phân tích, meme, thời lượng, lời đọc).
  agy đọc file này mỗi lần dựng, nên muốn đổi kiểu video thì sửa ở đây.
- **`languages/<lang>.yaml`**: font, giới hạn tốc độ đọc (`max_rate`), độ dài dòng phụ đề, giọng.
  Có thể đổi sang bản OmniVoice tinh chỉnh tiếng Việt bằng dòng `tts_model`.
- **`settings.yaml`**: đường dẫn agy, model, thời gian chờ, mức hạ tiếng gốc, nhạc nền, âm lượng −14 LUFS.

Thêm ngôn ngữ mới: chép một file yaml trong `languages/`, đổi `code`, font, `max_rate`, rồi tạo giọng mẫu.

## Khi có lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| `agy chưa đăng nhập` | Xoá file `.agy_login_ok`, chạy lại `ShortsForge.bat` để đăng nhập lại |
| agy chạy mãi không xong | Tăng `agy.run_timeout_sec` / `print_timeout` trong `settings.yaml`. Xem `jobs/<job>/logs/agy.log` |
| `agy chưa viết đúng kế hoạch dựng sau khi sửa` | Lỗi cụ thể nằm trong thông báo và `jobs/<job>/FIX.md`. Có thể tăng `agy.retries` |
| Vòng tròn / mũi tên lệch chỗ | Sửa toạ độ trong `out/edit_plan.json` rồi chạy `cli.py rerender`. Bật *agy xem lại bản cuối* để agy tự sửa |
| Dựng hình chậm | Đặt `render.encoder: h264_nvenc` trong `settings.yaml` để nén bằng card NVIDIA |
| agy dừng để hỏi quyền | Giữ `agy.skip_permissions: true`, hoặc cho phép thư mục `jobs` trong cài đặt của agy |
| `PyTorch không thấy GPU` | Cập nhật driver NVIDIA, rồi chạy lại `ShortsForge.bat` (nó tự cài lại PyTorch hợp với card) |
| Card GTX 10xx đọc chậm | Bình thường: card đời cũ chạy float32. Giảm `tts.num_step` xuống 16 trong `settings.yaml` để nhanh hơn |
| `No module named 'triton'` | Tool đã tắt kernel cần triton (`USE_HUB_KERNELS=NO`) và giữ `tts.attn_implementation: sdpa`. Nếu vẫn lỗi, gửi `logs/errors.log` |
| `Mô tả giọng có từ không hỗ trợ` | Chỉ dùng các từ: male/female; child, teenager, young adult, middle-aged, elderly; very low pitch … very high pitch; whisper; … accent |
| Giọng mặc định nghe không hợp | Tạo giọng mới ở tab **Tạo giọng đọc**, hoặc đổi `design` trong yaml |
| Chữ hiện ô vuông | Thiếu font: chạy lại `ShortsForge.bat` khi có mạng, kiểm tra `fonts` trong yaml |

## Test

```bash
.venv\Scripts\python -m pytest -q
```

Test dùng một agy giả (`tests/fake_agy.py`) và giọng giả (`SHORTSFORGE_FAKE_TTS=1`), nên chạy được
cả khi không có agy và GPU. Test chạy trọn 8 trạm, vòng sửa khi câu đọc quá nhanh, và sửa tay rồi đọc lại.

## Lưu ý

- agy tự dựng nên kết quả mỗi lần chạy có thể khác nhau. Code luôn kiểm tra 3 file agy trả về
  (đúng định dạng, đúng mốc thời gian, tốc độ đọc) và gửi lại agy sửa khi sai.
- `agy -p` từng có lỗi không in gì hoặc treo khi chạy qua subprocess, nên tool chạy agy trong
  pseudo-terminal (ConPTY qua `pywinpty` trên Windows) và đọc kết quả từ file, không dựa vào stdout.
- Hãy kiểm tra giấy phép của model OmniVoice bạn chọn trước khi dùng cho kênh có kiếm tiền.
  Clip nguồn cũng phải là clip bạn có quyền sử dụng.
- Trước khi agy xem clip, tool nghe lời thoại trong clip bằng Whisper (`openai/whisper-large-v3-turbo`, tải
  khoảng 1,6 GB lần đầu) và ghi kèm mốc giây vào `work/transcripts/`, để ô chat hiện đúng lúc người nói.
  Tắt bằng `asr: enabled: false` trong `settings.yaml`; lỗi ở bước này chỉ bị bỏ qua.
- Clip quay dọc được dựng kéo dài từ dưới tiêu đề xuống tận đáy màn hình; clip ngang giữ khuôn 4:3 ở giữa
  như video mẫu.
