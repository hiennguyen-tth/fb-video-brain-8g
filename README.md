# fb-video-brain

Bộ não AI chạy **100% trên máy bạn** (MacBook M1, 8GB hoặc 16GB). Không dùng AI đám mây. Mạng chỉ dùng để tải model lần đầu và upload lên Facebook.

Có hai cách dùng:

1. **Xử lý video có sẵn**: thả video vào `inbox/`, chương trình nghe, dịch, lồng tiếng, viết caption, cắt Reels, gắn logo rồi đăng.
2. **Video người que tự động**: một lệnh tự nghĩ chủ đề, viết truyện, dựng hoạt hình người que có giọng kể và nhạc gốc, rồi đăng. Hình do code vẽ nên không có bản quyền hình.

## Cài đặt (một lần)

```bash
brew install ollama ffmpeg-full python@3.12
ollama pull qwen3.5:4b            # máy 16GB trở lên: qwen3.5:9b
cd fb-video-brain
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

- Cần `ffmpeg-full` (bản `ffmpeg` thường thiếu phụ đề). Kiểm tra: `ffmpeg -filters | grep subtitles` phải ra một dòng.
- Máy 8GB: chạy `./start_ollama_8gb.sh` ở một cửa sổ, `caffeinate -i python main.py run` ở cửa sổ khác. Đóng bớt ứng dụng nặng.
- Facebook: điền Page trong `pages.json` (mẫu: `pages.example.json`), lấy token bằng `python get_page_token.py <TOKEN>`.
- Lỗi "các file KHÔNG cùng phiên bản": chép đè lại các file chương trình báo thiếu rồi chạy lại.

## Lệnh hay dùng

```bash
python main.py run                 # theo dõi inbox/, tự xử lý video thả vào
python main.py list                # danh sách video và trạng thái
python main.py report [số]         # video chính và clip đã lên Page nào, lỗi gì
python main.py approve 3           # đăng video số 3   (--at next: hẹn khung giờ kế tiếp)
python main.py retry 3             # chạy tiếp video bị lỗi (--fresh: làm lại từ đầu)
python main.py reject 3            # bỏ video số 3

python main.py stickauto           # MỘT LỆNH: dựng tập kế tiếp, xếp vào lịch POST_SLOTS (đăng ngay: --at now)
python main.py stickauto --count 3 # 3 video, xếp vào các khung giờ
python main.py stickauto --every 8 # cứ 8 giờ làm và đăng 1 video
python main.py stickauto --no-post # chỉ tạo bản nháp để duyệt
python main.py stickbattle         # ĐẠI CHIẾN VŨ ĐẠO: hai nhân vật thi nhảy, người xem bình chọn 1 hay 2
python main.py stickdance          # video 3 người que nhảy dance
python main.py stickstory "chủ đề" # kể chuyện (hoặc --script kich_ban.txt)
python main.py music --seconds 60  # chỉ tạo nhạc dance gốc

python main.py voicecheck          # xem CHÍNH XÁC giọng nào đang được dùng và vì sao (khi giọng không đổi)
python main.py voicetest           # nghe thử các giọng đọc (--speakers: từng người nói)
python main.py musiclist           # xem nhạc của bạn trong music/ và music/loi/
python main.py disk                # ổ đĩa còn bao nhiêu, thứ gì chiếm chỗ
python main.py clean               # xoá file của video đã đăng xong (--deep: dọn mọi thứ còn sót)
```

## Cấu hình hay chỉnh trong `.env`

| Muốn | Đặt |
|---|---|
| Tự đăng, xếp vào khung giờ | `AUTO_PUBLISH=true`, `POST_SLOTS=11:30,19:30` |
| Video chính và clip lên cùng một giờ | `POST_TOGETHER=true` |
| Không cắt clip, không làm video tóm tắt, không lồng tiếng | `CLIPS_ENABLED=false`, `RECAP_ENABLED=false`, `DUB_ENABLED=false` |
| Model dịch riêng (khuyên dùng TranslateGemma) | `TRANSLATE_MODEL=translategemma` rồi `ollama pull translategemma` |
| Đổi giọng đọc | `TTS_VOICE` (mã giọng VieNeu), `TTS_SPEED`, `TTS_MODE` (nghe thử bằng `voicetest`) |
| Dùng phụ đề có sẵn của video | `SUBS_SOURCE=auto` (đặt `whisper` để luôn để AI nghe) |
| Gắn link Shopee vào bài người que | `STICK_LINK=false` để tắt (mặc định bật) |
| Nhạc KHÔNG lời của bạn | bỏ file `.mp3`/`.wav` vào `music/` (dùng cho mọi video) |
| Nhạc CÓ LỜI của bạn | bỏ vào `music/loi/` (chỉ dùng cho video nhảy và đại chiến vũ đạo, vì truyện có giọng kể sẽ bị chồng tiếng). Ghi nhịp và đoạn bắt đầu vào tên file: `ten_bai_128bpm_start52.mp3` |
| Upload chậm, đứt mạng | `PARALLEL_PAGES=false`; upload dở tự nối tiếp khi chạy lại |

## Nền tranh vẽ bằng AI (chạy trên máy, một lần)

Thay nền vẽ phẳng bằng nền tranh minh hoạ do AI vẽ ngay trên máy. Nhân vật có viền đậm, má hồng, điểm sáng ở mắt cho nổi trên nền.

**Cách A, dùng Ollama (khuyên dùng, không cần cài thêm thư viện):** Ollama trên macOS đã có tính năng vẽ ảnh (thử nghiệm). Mô hình Qwen bạn đang dùng chỉ viết chữ, không vẽ được, nên cần tải thêm mô hình vẽ FLUX.2 Klein 4B (giấy phép Apache 2.0, dùng thương mại được, khoảng 5.7GB):
   ```
   ollama pull x/flux2-klein:4b
   python main.py aibg
   ```
   Chương trình tự thấy Ollama có mô hình vẽ và dùng luôn. Máy 8GB mà báo hết bộ nhớ hoặc quá chậm: thử bản nhẹ hơn `ollama pull x/flux2-klein:4b-fp8` rồi đặt `AIBG_OLLAMA_MODEL=x/flux2-klein:4b-fp8` trong `.env`. Cập nhật Ollama lên bản mới nếu lệnh pull báo lỗi.

**Cách B, dùng diffusers:** `pip install -r requirements-ai.txt` rồi `python main.py aibg` (mô hình DreamShaper 8, tải khoảng 2GB). Muốn ép dùng cách này: `AIBG_ENGINE=diffusers`.

1. Vẽ 14 tấm (7 loại cảnh, mỗi loại 2 tấm), khoảng 20 đến 40 phút trên M1 8GB.
2. Mở thư mục `backgrounds/` xem. Tấm nào không ưng thì xoá rồi chạy lại `python main.py aibg` (chỉ vẽ lại tấm thiếu). Vẽ lại một cảnh: `python main.py aibg --only rain --force`.
3. Từ đó mọi video tự dùng nền tranh, mỗi video chọn ngẫu nhiên một tấm cho mỗi loại cảnh. Mưa và tuyết vẫn rơi chồng lên.

Có thể tự bỏ ảnh dọc 9:16 của bạn vào `backgrounds/`, đặt tên `park_3.png`, `indoor_3.jpg`... (các cảnh: park, street, indoor, night, beach, winter, rain). Tắt viền nhân vật: `STICK_OUTLINE=false` trong `.env`.

## Đăng lên YouTube (Shorts)

Video hoạt hình tự làm được đăng lên cả Page Facebook và kênh YouTube, **cùng tiêu đề, cùng giờ hẹn**. Video dọc dưới 3 phút YouTube tự xếp vào Shorts. Video hẹn giờ được tải lên ở chế độ riêng tư kèm giờ công khai, đến giờ YouTube tự công khai (máy không cần bật). File video chỉ bị dọn khi đã lên **cả Facebook lẫn YouTube**.

**Cài đặt một lần (khoảng 15 phút):**

1. Cài thư viện: `pip install -r requirements.txt`
2. Vào https://console.cloud.google.com, đăng nhập đúng tài khoản Google sở hữu kênh YouTube, tạo dự án mới (vd `QueTeu`).
3. Menu **APIs & Services → Library**, tìm **YouTube Data API v3**, bấm **Enable**.
4. Menu **Google Auth Platform**: bấm **Get started**, điền tên ứng dụng (vd `Que Teu Uploader`) và email của bạn, chọn đối tượng **External**, đồng ý điều khoản, **Create**.
5. Trong **Google Auth Platform → Audience**: mục *Test users* bấm **Add users**, thêm Gmail của bạn. Sau đó bấm **Publish app** (chuyển sang *In production*) để không bị đăng xuất sau 7 ngày.
6. Trong **Google Auth Platform → Clients**: **Create client**, loại **Desktop app**, **Create**, rồi bấm **Download JSON** ngay (khoá bí mật chỉ hiện một lần). Đổi tên file thành `client_secret.json`, bỏ vào thư mục dự án.
7. Thêm vào `.env`:
   ```
   YT_ENABLED=true
   YT_MADE_FOR_KIDS=false
   ```
   (`YT_MADE_FOR_KIDS` bạn phải tự quyết theo nội dung. `true` thì YouTube tắt bình luận.)
8. Chạy `python main.py ytlogin`. Trình duyệt mở ra: chọn tài khoản (nếu có nhiều kênh, chọn đúng kênh). Gặp màn hình **"Google hasn't verified this app"** thì bấm **Advanced → Go to ... (unsafe)** (đây là ứng dụng của chính bạn), rồi **Continue / Allow**. Terminal báo tên kênh là xong.

**Dùng hằng ngày:** không cần làm gì thêm, mọi lệnh đăng (`stickauto`, `approve`) tự đăng cả YouTube.

| Việc | Lệnh |
|---|---|
| Đăng bù video còn thiếu YouTube (vd hôm trước chạm giới hạn) | `python main.py ytupload --pending` |
| Đăng riêng một video lên YouTube | `python main.py ytupload 12 --at next` |
| Xem video nào đã lên Facebook/YouTube | `python main.py report` |
| Đăng nhập lại (đổi kênh, hoặc báo hết hạn) | `python main.py ytlogin` |

**Lưu ý:** mặc định mỗi dự án được tải lên 100 video/ngày qua API, nhưng kênh mới có thể bị YouTube giới hạn số video mỗi ngày. Nếu chạy `--count 21` mà bị báo giới hạn, Facebook vẫn đăng đủ, hôm sau chạy `ytupload --pending`. Chỉ video hoạt hình tự làm được đăng YouTube (`YT_ONLY_STICK=true`), vì video lấy từ nguồn khác dễ bị Content ID.

## Bộ truyện dài tập "Que Tếu – Mùa 1: Khu phố vui nhộn" (mặc định)

180 tập, 5 mùa, đăng theo thứ tự (Mùa 1-2: `series.py`, Mùa 3-5: `season3.py`…`season5.py`). Mùa 1 gồm 6 mạch truyện mỗi mạch 10 tập: Hàng xóm mới · Trường học vui nhộn · Bếp nhà Tếu · Biệt đội thú cưng · Mùa đông đến · Chờ Noel và cuối năm. Mỗi video có nhãn **TẬP n** ở góc, caption ghi "Tập n/180" và tên mạch truyện. Làm hết 180 tập thì tự chuyển sang truyện lẻ viết sẵn.

**Lịch 30 ngày, 3 bài mỗi ngày (2 tập truyện + 1 đại chiến vũ đạo):**

1. Trong `.env`: `POST_SLOTS=11:30,17:30,20:30` (đổi giờ tuỳ bạn).
2. Mỗi tuần chạy một lần: `python main.py stickauto --kind mix --count 21` → dựng 14 tập + 7 đại chiến và **hẹn giờ sẵn cho 7 ngày** (máy không cần bật suốt). Chạy 4 đến 5 lần là đủ 30 ngày.
3. Hoặc để máy tự làm mỗi ngày: `caffeinate -i python main.py stickauto --kind mix --count 3 --every 24` (máy phải bật và không ngủ).
4. Xem tiến độ: `python main.py series`. Một tập bị lỗi muốn làm lại: `python main.py series --next 5`.
5. Lần đầu nên chạy thử `python main.py stickauto --kind mix --count 3 --no-post` để xem trước 3 video.

## Series "Que Tếu": truyện hài hoạt hình

- **Truyện viết sẵn (mặc định, `STICK_SOURCE=library`):** thư viện 22 truyện hài 5 cảnh (file `gags.py`), câu chữ tiếng Việt tự nhiên có mở đầu, rắc rối và kết bất ngờ. Tiêu đề, câu giật gân và caption đều viết tay nên không bao giờ ra câu vô nghĩa. Không cần bật AI. Chương trình nhớ truyện đã đăng và dùng hết cả thư viện rồi mới lặp lại.
- **Dàn nhân vật cố định** để người xem nhớ và quay lại: **Tí Tếu** (xanh, hậu đậu), **Mít Ướt** (đỏ, hay khóc nhè), **Gấu Trúc Bông**, **Mèo Mướp**, **Cún Vàng**, **Thỏ Bông**. Tên chung chung như "Robot Que", "Người que" bị chặn và đổi sang nhân vật cố định.
- **AI tự viết truyện (tuỳ chọn):** `STICK_SOURCE=ai` hoặc `python main.py stickauto --source ai`. `mix` xen kẽ hai loại. AI hỏng hoặc viết không đạt thì tự quay về truyện viết sẵn. Thêm truyện của riêng bạn bằng cách sửa danh sách `GAGS` trong `gags.py`.
- Đổi tên series trong `.env`: `STICK_SERIES=Tên của bạn` (hiện nhỏ ở góc video và cuối caption), hashtag cố định: `STICK_HASHTAGS`.

## Lời kể và hình ảnh khớp nhau

- Giọng được đọc **theo từng vế câu**; mỗi vế có động tác, phụ đề và **đồ vật** riêng (`props.py`): lời kể nhắc "hộp quà", "chiếc ô", "tô mì", "xe buýt"... thì đồ vật đó hiện ra đúng lúc. "Mở" thì nắp mở, "lắc" thì rung, nhân vật được nhắc ở giữa cảnh thì xuất hiện đúng lúc (chui ra từ hộp nếu lời kể nói "bên trong").
- Không vẽ đồ vật bị phủ định hay chỉ là so sánh: "quên mang ô", "lăn như quả bóng", "mùi cá", "đã biến mất", "tiếng đồng hồ".
- Hiệu ứng âm thanh kiểu phim hoạt hình tự tạo bằng code (`sfx.py`, không vướng bản quyền).
- Sau mỗi video, chương trình **tự đo lại từ file mp4** (`qa.py`): tiếng có lệch không, mỗi vế có tiếng đúng lúc không, đồ vật và nhân vật có hiện ra đúng lúc lời kể nhắc tới không, phụ đề có khớp không.

## Nhạc có lời và bản quyền

Nhạc thương mại đang trend (TikTok, Spotify...) **có bản quyền**. Đăng lên Facebook không có giấy phép thì thường bị tắt tiếng, chặn hoặc bị hạn chế Page. Chương trình không tải nhạc và không có cách né dò bản quyền. Cách an toàn:

- **Kho nhạc miễn phí của Meta** https://www.facebook.com/sound/collection/ : dùng được trên Facebook và Instagram, kể cả tài khoản doanh nghiệp, có bộ lọc **"Giọng"** để tìm nhạc có lời và mục **"Reels Sound"**, **"Top Songs"**. Tải về (bạn tự đồng ý điều khoản) rồi bỏ vào `music/loi/`.
- Nhạc có lời chỉ nên dùng cho **video nhảy và đại chiến vũ đạo**. Video kể chuyện có giọng kể nên dùng nhạc không lời.
- Dùng nhạc trending thật sự của Facebook: sau khi đăng, thêm âm thanh trong ứng dụng Facebook hoặc Meta Business Suite (thao tác thủ công).

## Chủ đề: truyện hài và đại chiến vũ đạo

- **Đại chiến vũ đạo** (`stickbattle`): Tí Tếu và Mít Ướt thi nhảy 3 vòng, có bảng điểm, khán giả phản ứng, người thắng cầm cúp, cuối video mời **bình luận 1 hoặc 2** để chọn người nhảy đỉnh hơn (kéo bình luận tốt hơn video nhảy suông).
- `stickauto --kind mix`: cứ 2 truyện hài thì 1 đại chiến vũ đạo.

## Truyện người que: để hình có nghĩa

- AI viết truyện **hai bước** (cốt truyện 4 ý, rồi từng cảnh bám cốt truyện), mặc định 6 cảnh. Chương trình **tự kiểm tra chất lượng**: truyện quá ngắn, lặp ý, quá nhiều nhân vật, nhân vật không làm gì, lời kể không phải tiếng Việt thì bị chặn và viết lại (tối đa 3 lần), vẫn hỏng thì làm video nhảy.
- Hình **khớp lời kể**: lời kể nói "chạy, khóc, ngã, nghĩ..." thì nhân vật diễn đúng như vậy, kèm biểu tượng (!, ?, tim, bóng đèn, Zzz...).
- Nhân vật có tên chứa **mèo, chó, gấu, gấu trúc/panda, thỏ, heo** (vd "Mèo Mướp", "Gấu Trúc Bông") được vẽ thành đúng con vật, còn lại là người que.
- **Thiết kế cho Reels:** truyện 5 cảnh (khoảng 20 giây), câu giật gân **to** ở giây đầu, máy quay phóng vào một nhịp ngay giây 0 để hình không đứng yên, nhân vật to, chữ nằm trong vùng không bị thanh giao diện Facebook che. Nền nhất quán, có nền mùa đông và mưa khi lời kể nhắc tới.
- **Bài đăng người que** dùng hashtag riêng (`STICK_HASHTAGS`) và **có gắn link và bình luận link** như mọi video (`STICK_LINK=true`). Muốn tắt thì đặt `STICK_LINK=false`.
- Muốn kiểm soát hoàn toàn: tự viết kịch bản (`--script`) hoặc chạy `stickauto --no-post` để xem truyện in ra trước khi đăng.

## Tên riêng và chủ đề

- `names.txt` (mẫu: `names.example.txt`): ghi tên nhân vật cho dịch và lồng tiếng đúng. Dạng `tên gốc = tên Việt | cách đọc ; tên hay bị nghe nhầm`. Tên bạn ghi là bắt buộc, AI không được đè.
- `topics.txt` (mẫu: `topics.example.txt`): danh sách chủ đề truyện, mỗi dòng một chủ đề. Dùng hết thì AI tự nghĩ chủ đề mới.

## Dọn dẹp

- **Tự động** (mặc định `AUTO_CLEAN=true`): đăng xong lên mọi Page thì xoá file render, thư mục tạm, thư mục video người que, và video gốc nếu `CLEAN_ORIGINALS=true`. Bản nháp caption trong `drafts/` và danh sách job được giữ.
- **Dọn ngầm**: mỗi lần chạy, chương trình xoá video người que dựng dở bị bỏ lại, file nghe thử giọng cũ, thư mục mồ côi. Video đang chờ duyệt, nhạc bạn tạo bằng `music` và thứ vừa được ghi gần đây không bao giờ bị xoá.
- **Thủ công**: `python main.py clean --deep` (có hỏi trước khi xoá).
- **RAM**: model AI được đẩy ra khỏi RAM sau mỗi bước và trước khi nghỉ giữa các lượt `--every`.


## Giọng đọc: VieNeu-TTS (chạy local)

Chương trình dùng [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS), giọng đọc tiếng Việt chạy hoàn toàn trên máy bạn (CPU, không cần GPU).

- Cài: `pip install -r requirements.txt` (đã có `vieneu`). Lần chạy đầu tiên mô hình tự tải về thư mục `voices/huggingface/` (cần mạng một lần), sau đó chạy offline.
- Nghe thử mọi giọng có sẵn: `python main.py voicetest`, chọn giọng ưng ý rồi ghi mã giọng vào `.env`: `TTS_VOICE=<mã giọng>`. Để trống là giọng mặc định.
- Đổi tốc độ: `TTS_SPEED=0.9` (nhỏ hơn 1 là đọc nhanh hơn). Máy yếu bị chậm: `TTS_MODE=v3nano`.
- Muốn dùng giọng có sẵn của macOS thay thế: `TTS_ENGINE=say` và `TTS_SAY_VOICE=Linh`.
- Kiểm tra giọng đang dùng: `python main.py voicecheck`.
- Lưu ý bản quyền: xem điều khoản của mô hình bạn dùng trên trang VieNeu-TTS trước khi dùng giọng đọc cho kênh kiếm tiền.
- Đã bỏ Piper. Dòng `TTS_VOICE=vi_VN-...` cũ trong `.env` được tự bỏ qua.
