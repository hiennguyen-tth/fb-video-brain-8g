"""Bộ truyện dài tập "Que Tếu – Mùa 1: Khu phố vui nhộn" (60 tập, đăng theo thứ tự).

6 mạch truyện, mỗi mạch 10 tập, tập nào cũng kết bằng một điểm nhấn hoặc cú treo nhẹ dẫn sang tập sau:
  1. Hàng xóm mới      – Gấu Trúc Bông chuyển đến, kho trúc bị trộm, thám tử Thỏ Bông bắt được Cáo Láu Cá (cô đơn, không ai mời tiệc).
  2. Trường học vui nhộn – lớp Cô Giáo Hoa, Bé Na, Bác Bảo Vệ; kết bằng hội thi tài năng.
  3. Bếp nhà Tếu     – Tí Tếu tập nấu ăn, Heo Mập làm giám khảo cuộc thi nấu ăn khu phố; kết bằng "Mèo Mướp mất tích!".
  4. Biệt đội thú cưng – Cún, Mèo, Thỏ, Chuột Nhắt lập biệt đội; kết bằng cái chai thư ở bãi biển báo mùa đông.
  5. Mùa đông đến    – người tuyết bí ẩn xuất hiện mỗi sáng; thủ phạm là Ông Nội (tập 50).
  6. Chờ Noel và cuối năm – lá thư Noel, Cáo đổi tính, ông già Noel hóa ra là Ông Nội; kết bằng cái thùng bí ẩn của Mùa 2.
Nhân vật cố định (gags.CAST): Tí Tếu (xanh, hậu đậu), Mít Ướt (đỏ, hay khóc nhè), Gấu Trúc Bông (tham ăn, hiền), Mèo Mướp (lười),
Cún Vàng (hiếu động), Thỏ Bông (thông minh), Heo Mập (đầu bếp), Bé Na, Bác Bảo Vệ, Cô Giáo Hoa, Ông Nội, Cáo Láu Cá, Hổ Con Ham Ăn,
Chuột Nhắt Tí.
Mỗi dòng giống thư viện gags.py:  lời kể | nền | Tên:hành động | Tên: thoại  (ô giữ chỗ {A} {B} {PANDA} {CAT} {DOG} {RABBIT} {PIG}
{NA} {BV} {GV} {NOI} {FOX} {TIGER} {MOUSE}). Lời kể ngắn (tối đa ~16 từ), mỗi truyện 5 cảnh: mở bằng câu giật, rắc rối, leo thang,
bất ngờ ở cảnh 4-5."""
SEASON = "Mùa 1: Khu phố vui nhộn"
ARCS = [(1, "Hàng xóm mới"), (11, "Trường học vui nhộn"), (21, "Bếp nhà Tếu"), (31, "Biệt đội thú cưng"),
        (41, "Mùa đông đến"), (51, "Chờ Noel và cuối năm")]
EPISODES = []
_CUR = {"season": 3, "start": 91}  # mùa đang nạp từ season3.py, season4.py... (xem cuối file)


def E(title, hook, caption, tags, *lines):
    n = len(EPISODES) + 1
    sn, en = (1, n) if n <= 60 else (2, n - 60) if n <= 90 else (_CUR["season"], n - _CUR["start"] + 1)
    EPISODES.append({"id": f"s{sn}e{en:02d}", "episode": n, "title": title, "hook": hook, "caption": caption,
                     "tags": list(tags), "lines": list(lines)})


def arc_of(n):
    return [name for start, name in ARCS if start <= n][-1]


# ============================== Mạch 1: Hàng xóm mới ==============================
E("Cái thùng khổng lồ của hàng xóm mới tự rung lắc!", "Cái thùng khổng lồ tự rung lắc!",
  "Hàng xóm mới chuyển đến cùng một cái thùng bí ẩn, và có ai đó đang rình sau bụi cây. Bạn đoán đó là ai? Bình luận nhé!",
  ["#gautruc", "#hangxommoi"],
  "Xe tải vừa dừng, một cái thùng khổng lồ đang tự rung lắc! | street | {A}:surprise",
  "{PANDA} nhảy xuống xe, nhờ {A} khiêng giúp. | street | {PANDA}:jump, {A}:wave | {PANDA}: Nhẹ như bông thôi!",
  "{A} ôm thùng nhấc lên, chân run bần bật rồi ngã ngửa. | street | {A}:fall, {PANDA}:surprise",
  "Nắp thùng bật tung, cả trăm bó trúc bay khắp phố! | street | {A}:surprise, {PANDA}:surprise",
  "{PANDA} thì thầm: trúc này là bí mật nhé! Sau bụi cây, Cáo rình. | street | {PANDA}:talk, {A}:point, {FOX}:think")
E("Bữa tiệc chỉ toàn trúc: ai dám ăn?", "Bữa tiệc này chỉ có trúc?!",
  "Bữa tiệc làm quen có thực đơn toàn trúc, và một bó trúc bí ẩn biến mất. Bạn có dám ăn thử trúc không? Bình luận nhé!",
  ["#gautruc", "#vuive"],
  "{PANDA} mời cả xóm dự tiệc, nhưng bàn ăn chỉ có trúc! | indoor | {PANDA}:wave, {A}:surprise, {B}:surprise",
  "{A} lén nhét trúc vào túi áo, còn {B} cắn thử một miếng. | indoor | {A}:think, {B}:talk",
  "{B} nhăn mặt vì trúc cứng như gỗ rồi khóc ré lên. | indoor | {B}:cry, {PANDA}:think",
  "{PANDA} cười hiền, bưng ra một đĩa trúc chiên giòn thơm phức. | indoor | {PANDA}:laugh, {A}:surprise, {B}:surprise",
  "{PANDA} đếm lại thấy thiếu một bó, trúc trong túi {A} còn nguyên! | indoor | {PANDA}:surprise, {A}:surprise, {B}:think")
E("Giữa đêm, tiếng gì rung chuyển cả khu phố?", "Giữa đêm, tiếng gì rền vang thế?",
  "Tiếng ngáy to đến mức rung cả cửa sổ, và còn một dấu chân đáng ngờ trên cỏ. Nhà bạn có ai ngáy to không? Tag người đó nhé!",
  ["#haihuoc", "#gautruc"],
  "Nửa đêm, {A} giật mình vì một tiếng ầm ầm rung cả nhà. | night | {A}:surprise",
  "{A} rủ {B} đi cùng, hai bạn rón rén lần theo tiếng động. | night | {A}:walk, {B}:walk",
  "Qua cửa sổ, họ thấy {PANDA} đang ngủ say, ngáy to như máy kéo. | night | {PANDA}:sit, {A}:point, {B}:laugh",
  "Mỗi tiếng ngáy làm chồng trúc rung bần bật, đổ lăn ra sân. | night | {PANDA}:sit, {B}:surprise, {A}:laugh",
  "Lúc về, {A} chỉ tay vào dấu chân lạ trên cỏ, dẫn tới bụi cây. | night | {A}:point, {B}:surprise")
E("Món quà làm quen: quà gì mà tích tắc tích tắc?", "Hộp quà này kêu tích tắc!",
  "Tặng đồng hồ báo thức cho bạn hay ngủ nướng, vừa tinh nghịch vừa có tâm. Bạn sẽ tặng gì cho hàng xóm mới? Bình luận nhé!",
  ["#gautruc", "#vuive"],
  "{A} gói một hộp quà thật đẹp để tặng hàng xóm mới. | street | {A}:walk",
  "{PANDA} mở hộp quà ra ngay trước cửa, mắt sáng lấp lánh. | street | {PANDA}:surprise, {A}:clap",
  "Bên trong là chiếc đồng hồ báo thức to tướng, kim kêu tích tắc. | street | {A}:point, {PANDA}:surprise",
  "{PANDA} cảm ơn rối rít, hứa từ mai sẽ dậy sớm. | street | {PANDA}:laugh, {A}:clap",
  "Đêm đó, {PANDA} vặn nhầm chuông sang ba giờ sáng mà chẳng hay biết. | night | {PANDA}:sit")
E("Chuông reo lúc 3 giờ sáng: cả xóm tỉnh giấc!", "Ba giờ sáng mà chuông reo vang!",
  "Dậy lúc ba giờ sáng để tập thể dục thì sẽ ra sao? Bạn có từng đặt nhầm báo thức chưa? Kể mình nghe nhé!",
  ["#vuive", "#gautruc"],
  "Reng reng! Ba giờ sáng, chuông reo khiến {PANDA} bật dậy. | night | {PANDA}:surprise",
  "{PANDA} tưởng trời sáng, hấp tấp chạy ra sân tập thể dục. | night | {PANDA}:run",
  "Trong bóng tối, {PANDA} vấp phải chậu cây rồi ngã đánh rầm. | night | {PANDA}:fall",
  "{A} thò đầu ra cửa sổ, tóc tai bù xù, mắt nhắm mắt mở. | night | {A}:talk | {A}: Mới ba giờ thôi mà!",
  "Cả khu phố thức giấc, rồi đèn đường tắt phụt, tối om. | night | {A}:surprise, {PANDA}:surprise")
E("Mất điện: đôi mắt xanh lè trong bóng tối là ai?", "Mất điện! Ai có đôi mắt phát sáng?",
  "Mất điện, bóng tối và một đôi mắt phát sáng lơ lửng. Bạn có sợ bóng tối không? Bình luận nhé!",
  ["#vuive", "#meocon"],
  "Khu phố tối om, {B} sợ quá bám chặt tay {A}. | night | {B}:cry, {A}:idle",
  "{A} kể chuyện cười cho bạn bớt run, nhưng {B} vẫn khóc nhè. | night | {A}:talk, {B}:cry",
  "Bỗng có hai đốm sáng xanh lè bay lơ lửng trong bóng tối! | night | {A}:surprise, {B}:surprise",
  "Hai bạn hét toáng lên, nhưng đôi mắt kia chỉ kêu meo một tiếng. | night | {A}:surprise, {B}:surprise, {CAT}:sit",
  "Điện sáng lại, {CAT} ngáp dài, {PANDA} hét: kho trúc biến mất rồi! | night | {CAT}:sit, {PANDA}:surprise")
E("Kho trúc cả năm biến mất không dấu vết!", "Kho trúc cả năm bỗng biến mất sạch!",
  "Cả kho trúc của Bông biến mất, chỉ còn một nhúm lông màu cam. Bạn đoán ai là thủ phạm? Bình luận nhé!",
  ["#gautruc", "#bian"],
  "Kho trúc trống trơn, {PANDA} ngồi bệt xuống sân và khóc ròng. | park | {PANDA}:cry, {B}:surprise",
  "{B} khóc còn to hơn cả {PANDA}, nước mắt chảy thành vũng. | park | {B}:cry, {PANDA}:cry",
  "{A} cúi xuống tìm dấu vết, chỉ tay vào một nhúm lông màu cam. | park | {A}:point, {B}:surprise",
  "{A} giơ nhúm lông lên và hỏi: ai có cái đuôi xù màu cam nào? | park | {A}:talk, {PANDA}:think",
  "Bỗng {RABBIT} xuất hiện, đeo kính lúp: vụ này để thám tử lo! | park | {A}:surprise, {B}:surprise, {RABBIT}:point")
E("Thám tử Thỏ Bông giăng bẫy bắt kẻ trộm trúc", "Thám tử Thỏ giăng bẫy bắt trộm!",
  "Thỏ Bông nghĩ ra cái bẫy chuông cực mưu mẹo để bắt kẻ trộm trúc. Bạn đoán ai sắp sập bẫy? Bình luận nhé!",
  ["#thocon", "#bian"],
  "Tối hôm đó, {RABBIT} soi kính lúp lên nhúm lông, tuyên bố: lông cáo! | night | {RABBIT}:point, {PANDA}:surprise",
  "{RABBIT} buộc một chiếc chuông nhỏ vào bó trúc làm mồi nhử. | night | {RABBIT}:think, {PANDA}:wave",
  "Cả nhóm nấp sau bụi cây, nín thở chờ đợi mãi. | night | {PANDA}:sit, {A}:sit, {RABBIT}:sit",
  "Ting ting! Một cái bóng cam chộp lấy bó trúc rồi chạy vụt đi. | night | {RABBIT}:surprise, {PANDA}:surprise, {FOX}:run",
  "Cả nhóm đuổi theo, nhưng {A} vấp ngã đè trúng Cáo, bắt quả tang! | night | {A}:fall, {FOX}:surprise, {RABBIT}:point")
E("Vì sao Cáo ăn trộm trúc? Lý do khiến ai cũng bất ngờ", "Cáo ăn trộm vì lý do không ngờ!",
  "Hóa ra Cáo ăn trộm trúc vì một lý do rất đáng thương. Nếu là bạn, bạn có tha thứ cho Cáo không? Bình luận nhé!",
  ["#vuive", "#baihoc"],
  "Cáo bị bắt quả tang, cúi gằm mặt, cái đuôi xù rũ xuống. | park | {FOX}:cry, {PANDA}:talk, {A}:point",
  "{PANDA} hỏi vì sao Cáo lấy trúc, Cáo bật khóc nức nở. | park | {FOX}:cry, {PANDA}:think, {A}:think",
  "Cáo kể: không ai mời mình dự tiệc, nên mình buồn lắm. | park | {FOX}:talk, {PANDA}:surprise, {A}:think",
  "Thì ra Cáo lấy trúc về tập nấu món chiên giòn để tặng {PANDA}! | park | {FOX}:talk, {PANDA}:surprise, {A}:surprise",
  "{PANDA} bật cười, mời Cáo nấu món chiên giòn cho cả xóm ngày mai! | park | {FOX}:jump, {PANDA}:laugh, {A}:clap")
E("Tiệc lớn của đầu bếp Cáo: khét lẹt mà cả xóm ăn sạch", "Đầu bếp Cáo nấu gì mà khét lẹt?",
  "Bữa tiệc đầu tiên của đầu bếp mới khét lẹt nhưng cả xóm vẫn ăn sạch. Bạn đã bao giờ ăn món khét mà vẫn khen ngon chưa? Kể nhé!",
  ["#vuive", "#gautruc"],
  "Sáng hôm sau, cả xóm tụ họp ngoài sân để dự tiệc của Cáo. | park | {A}:wave, {PANDA}:jump",
  "Cáo đội mũ cao ngất, hào hứng bưng ra một chảo trúc đen thui. | park | {FOX}:jump, {A}:surprise, {PANDA}:surprise",
  "Mọi người nhìn nhau, chẳng ai dám động đũa. | park | {A}:think, {PANDA}:think, {FOX}:cry",
  "{PANDA} nhắm mắt ăn thử, rồi reo lên: giòn rụm, thơm phức! | park | {PANDA}:laugh, {FOX}:surprise",
  "Cả xóm ăn sạch bách, đúng lúc {GV} bước tới báo: mai khai giảng! | park | {GV}:talk, {A}:surprise, {PANDA}:clap | {GV}: Mai đi học nhé!")

# ============================== Mạch 2: Trường học vui nhộn ==============================
E("Ngày đầu đi học: gấu trúc run như cầy sấy", "Gấu trúc lên bảng, run như cầy sấy!",
  "Ngày đầu đi học ai cũng run, may mà có bạn thân giải cứu. Ngày đầu đi học của bạn thế nào? Kể mình nghe nhé!",
  ["#gautruc", "#truonghoc"],
  "Sáng nay {PANDA} chính thức vào lớp, tim đập thình thịch. | indoor | {PANDA}:surprise, {A}:wave",
  "{GV} mời {PANDA} lên bảng tự giới thiệu trước cả lớp. | indoor | {GV}:point, {PANDA}:surprise",
  "{PANDA} run quá, đứng há miệng mà không nói nổi chữ nào. | indoor | {PANDA}:cry, {A}:think",
  "{A} đứng bật dậy, nói to: bạn này ăn trúc giỏi nhất thế giới! | indoor | {A}:talk, {PANDA}:surprise | {A}: Giỏi nhất thế giới!",
  "Cả lớp cười rộ, {PANDA} hết run, nhưng {GV} giao bài khó! | indoor | {PANDA}:laugh, {A}:surprise, {GV}:talk")
E("Bài tập bị chó ăn mất: nói thật mà không ai tin!", "Cún ăn mất bài tập thật á?",
  "Nói thật mà không ai tin, ai ngờ có bằng chứng ngay. Bạn từng đổ lỗi cho con vật nào chưa? Thú thật đi nhé!",
  ["#haihuoc", "#truonghoc"],
  "Ối! {A} mở cặp ra và hét lên: bài tập đâu mất rồi?! | indoor | {A}:surprise",
  "{A} đáp: thưa cô, bài tập của con bị chó ăn mất ạ! | indoor | {A}:talk, {GV}:think",
  "Cả lớp phá lên cười, vì ai cũng nghĩ {A} bịa chuyện. | indoor | {A}:cry, {GV}:laugh",
  "Bỗng {DOG} ngậm mẩu giấy rách chạy tới, vẫy đuôi rối rít. | indoor | {DOG}:run, {A}:point, {GV}:surprise",
  "{GV} nhìn mẩu giấy rồi bật cười: em được làm lại nhé! | indoor | {GV}:laugh, {A}:jump, {DOG}:sit")
E("Quả bóng kẹt trên cây: bác bảo vệ lộ tài lẻ", "Quả bóng bay vọt lên ngọn cây!",
  "Đá bóng quá mạnh làm bóng kẹt trên cao, và người giải cứu lại giấu tài lẻ. Hồi nhỏ bạn đá bóng có giỏi không? Bình luận nhé!",
  ["#haihuoc", "#truonghoc"],
  "Chuông ra chơi vang lên, {A} sút quả bóng bay vút lên ngọn cây. | park | {A}:jump",
  "Quả bóng kẹt trên cành cao, cả đám ngước nhìn mà bó tay. | park | {A}:think, {B}:cry",
  "{BV} bắc thang lên, nhưng thang quá ngắn, bác với mãi không tới. | park | {BV}:jump, {A}:point",
  "{BV} đành lắc mạnh thân cây, quả bóng rơi bộp xuống đầu {A}. | park | {BV}:jump, {A}:surprise",
  "{BV} cười khà khà: hồi trẻ bác là thủ môn giỏi nhất xóm đấy! | park | {BV}:laugh, {A}:clap, {B}:jump")
E("Học bảng cửu chương bằng… điệu nhảy", "Học thuộc bảng cửu chương bằng nhảy?",
  "Học bảng cửu chương bằng điệu nhảy, nhớ mãi không quên. Bạn có mẹo học bài nào hay không? Chia sẻ nhé!",
  ["#vuive", "#truonghoc"],
  "Mai thi toán mà {B} chưa thuộc bảng cửu chương, lo đến mất ngủ. | indoor | {B}:cry, {A}:think",
  "{NA} bày cách: vừa nhảy vừa đọc, mỗi bước là một phép nhân. | indoor | {NA}:dance, {B}:surprise",
  "Ba bạn múa may suốt buổi tối, hô vang: bảy nhân tám bằng năm mươi sáu! | indoor | {A}:dance, {B}:dance, {NA}:dance",
  "Sáng hôm sau, {B} làm bài mà chân cứ giật giật theo nhịp. | indoor | {B}:dance, {A}:laugh",
  "{GV} chấm cho {B} điểm mười, cả lớp xin học điệu nhảy ấy! | indoor | {B}:jump, {A}:clap, {GV}:laugh")
E("Ngủ gật trong lớp, cô gọi tên và câu trả lời trời ơi", "Ngủ gật bị cô gọi tên!",
  "Ngủ gật giữa giờ học rồi trả lời một câu khiến cả lớp cười ngất. Bạn từng ngủ gật trong lớp chưa? Thú thật đi nhé!",
  ["#haihuoc", "#gautruc"],
  "Trưa nóng nực, {PANDA} ngồi nghe giảng mà mắt cứ díp lại. | indoor | {PANDA}:sit, {A}:think",
  "Chỉ một lát sau, {PANDA} gục xuống bàn ngủ say, ngáy khe khẽ. | indoor | {PANDA}:sit, {A}:surprise",
  "{GV} bỗng gọi tên, {A} vội huých tay bạn gấu cho tỉnh. | indoor | {GV}:talk, {A}:point, {PANDA}:sit",
  "{PANDA} bật dậy, đáp to: dạ, con muốn ăn thêm trúc ạ! | indoor | {PANDA}:surprise, {A}:surprise | {PANDA}: Con xin thêm trúc ạ!",
  "Cả lớp cười ồ, {GV} cũng bật cười rồi tự ngáp dài một cái. | indoor | {GV}:laugh, {A}:laugh, {PANDA}:sit")
E("Thi chạy với Thỏ Bông: thua xa mà vẫn về nhất", "Thi chạy với thỏ, thắng kiểu gì?",
  "Thua xa người chạy nhanh nhất lớp nhưng vẫn về nhất bằng một cú ngã không ai ngờ. Bạn từng thi chạy ở trường chưa? Kể nhé!",
  ["#thachthuc", "#thocon"],
  "{A} dám thách {RABBIT}, người chạy nhanh nhất lớp, thi chạy! | park | {A}:point, {RABBIT}:talk",
  "Tiếng còi vang lên, {RABBIT} vọt đi nhanh như một mũi tên. | park | {RABBIT}:run, {A}:surprise",
  "{A} hụt hơi chạy sau, cách xa cả một đoạn dài. | park | {A}:run, {RABBIT}:run",
  "Gần tới đích, {RABBIT} dừng lại nhặt củ cà rốt ven đường. | park | {RABBIT}:walk, {A}:run",
  "{A} vấp ngã lăn tròn qua vạch đích, thành người về nhất! | park | {A}:fall, {RABBIT}:surprise")
E("Bí quyết học giỏi của Thỏ Bông khiến cả lớp ngã ngửa", "Thỏ giải toán trong một nốt nhạc?",
  "Cả lớp đổ xô đi học bí quyết của Thỏ Bông, và bí quyết thật sự thì không ai ngờ. Bạn có bí quyết học bài nào? Bình luận nhé!",
  ["#thocon", "#truonghoc"],
  "{RABBIT} giải xong bài toán khó nhất chỉ trong một nốt nhạc. | indoor | {RABBIT}:point, {A}:surprise, {NA}:surprise",
  "Cả lớp xúm lại hỏi bí quyết, {RABBIT} chỉ cười bí hiểm. | indoor | {RABBIT}:laugh, {A}:talk, {NA}:talk",
  "{A} lén nhòm sang vở bạn, thấy toàn là hình cà rốt! | indoor | {A}:think, {RABBIT}:idle",
  "Cả lớp bắt chước vẽ cà rốt khắp vở, nhưng điểm vẫn chẳng khá hơn. | indoor | {A}:cry, {NA}:cry",
  "Thì ra bí quyết thật sự của {RABBIT} là ngủ đủ giấc mỗi tối! | indoor | {RABBIT}:laugh, {A}:surprise, {NA}:clap")
E("Múa sai hướng mà vẫn thắng giải: chuyện gì xảy ra?", "Múa sai mà vẫn thắng giải?",
  "Một lần múa sai biến thành tiết mục sáng tạo nhất. Bạn từng đi diễn văn nghệ ở trường chưa? Kể mình nghe nhé!",
  ["#nhaydance", "#truonghoc"],
  "Sắp đến giờ văn nghệ, ba bạn run rẩy đứng sau tấm màn. | indoor | {A}:think, {B}:cry, {PANDA}:surprise",
  "Tới lượt họ, nhạc vang lên nhưng {PANDA} xoay ngược hướng. | indoor | {PANDA}:dance, {A}:surprise, {B}:surprise",
  "{A} và {B} hoảng hốt nhìn nhau, nhạc cứ ầm ầm vang lên. | indoor | {A}:surprise, {B}:surprise, {PANDA}:dance",
  "{A} nghĩ ra ngay, quay theo {PANDA}, biến lỗi thành điệu múa mới. | indoor | {A}:dance, {B}:dance, {PANDA}:dance",
  "Khán giả vỗ tay không ngớt, ba bạn nhận giải tiết mục sáng tạo nhất. | indoor | {A}:laugh, {B}:laugh, {PANDA}:jump")
E("Mở hộp cơm ra chỉ thấy tờ giấy: cơm đâu mất?", "Mở hộp cơm ra, chỉ thấy tờ giấy?",
  "Mở hộp cơm ra chỉ thấy tờ giấy, ai ngờ cơm nằm ngay ngăn dưới. Bạn có hay quên đồ không? Bình luận nhé!",
  ["#vuive", "#truonghoc"],
  "Giờ ăn trưa, {A} mở hộp cơm ra, bụng đói cồn cào. | indoor | {A}:jump",
  "Bên trong chỉ có một tờ giấy: mẹ quên bỏ cơm vào, con ráng nhé! | indoor | {A}:surprise",
  "{A} ôm bụng ỉu xìu, {B} và {NA} thấy vậy liền xúm lại. | indoor | {A}:cry, {B}:walk, {NA}:walk",
  "{NA} định chia cơm, thì {A} lật ngăn dưới lên: cơm ở đây này! | indoor | {NA}:talk, {A}:surprise, {B}:surprise",
  "Ăn xong, {NA} reo lên: mai trường thi tài năng, ai cũng phải đăng ký! | indoor | {NA}:jump, {A}:surprise, {B}:clap")
E("Không có tài năng gì, chỉ biết ngã: hội thi tài năng", "Không có tài năng gì thì sao?",
  "Không biết hát, không biết múa, chỉ biết ngã, nhưng lại làm cả trường cười ngất. Tài năng đặc biệt nhất của bạn là gì? Bình luận nhé!",
  ["#vuive", "#truonghoc"],
  "Cả lớp thi tài năng, {B} hát hay, {NA} múa đẹp. | indoor | {B}:talk, {NA}:dance, {A}:cry",
  "{A} bước lên sân khấu, run đến mức vấp ngay bậc thang. | indoor | {A}:fall",
  "{A} lăn một vòng, đứng dậy, cúi chào như đã tập cả năm. | indoor | {A}:wave, {B}:surprise",
  "Cả hội trường ôm bụng cười vỡ bụng, {GV} cũng cười đỏ cả mặt. | indoor | {GV}:laugh, {A}:surprise, {B}:laugh",
  "{A} nhận giải khán giả cười nhiều nhất, được thưởng bộ đồ nấu ăn! | indoor | {A}:jump, {GV}:clap, {B}:clap")

# ============================== Mạch 3: Bếp nhà Tếu ==============================
E("Tô mì cháy đen thui và vị giám khảo bất ngờ", "Tô mì này đen thui, ăn được không?",
  "Lần đầu tự nấu mì và cái kết cháy đen thui. Bạn từng nấu hỏng món gì chưa? Kể mình nghe nhé!",
  ["#haihuoc", "#bepnhatheu"],
  "Có bộ đồ nấu ăn mới, {A} hứa nấu tô mì ngon nhất thế giới. | indoor | {A}:talk",
  "{A} cho mì vào nồi rồi mải chơi game, quên cả canh lửa. | indoor | {A}:jump",
  "Mùi khét bay khắp nhà, {A} hốt hoảng chạy vào bếp. | indoor | {A}:run",
  "Tô mì cháy đen thui, cứng như viên gạch, {A} ôm mặt khóc. | indoor | {A}:cry",
  "{PIG} ghé qua nếm thử, khen giòn tan, rồi mời thi nấu ăn tuần sau! | indoor | {PIG}:laugh, {A}:surprise | {PIG}: Thi nấu ăn nhé!")
E("Thử thách ăn chanh không nhăn mặt: ai thắng?", "Ăn chanh không nhăn mặt nổi không?",
  "Thử thách ăn chanh không nhăn mặt, nghe dễ mà khó vô cùng. Bạn dám thử không? Tag người bạn muốn thách nhé!",
  ["#thachthuc", "#bepnhatheu"],
  "Để luyện vị giác, {B} thách {A} ăn chanh mà không nhăn mặt. | indoor | {B}:point, {A}:think | {B}: Dám không?",
  "{A} tự tin cắn một miếng to, mặt vẫn tỉnh bơ như tượng. | indoor | {A}:idle, {B}:surprise",
  "Một giây sau, mắt {A} nhắm tịt, miệng méo xệch, nước mắt trào ra. | indoor | {A}:cry, {B}:laugh",
  "{B} ôm bụng cười, rồi hùng hổ giật quả chanh đòi thử. | indoor | {B}:laugh, {A}:point",
  "{B} vừa liếm một cái đã nhảy dựng lên, chua đến rụng cả răng! | indoor | {B}:jump, {A}:laugh")
E("Chiếc bánh sinh nhật méo xệch nhưng đẹp nhất thế giới", "Bánh sinh nhật méo xệch, ai dám ăn?",
  "Chiếc bánh méo xệch mà vui nhất vì làm bằng cả tấm lòng. Bạn từng tự làm bánh tặng ai chưa? Kể nhé!",
  ["#vuive", "#bepnhatheu"],
  "Mai là sinh nhật {B}, hai bạn bí mật làm bánh tặng bạn. | indoor | {A}:talk, {PANDA}:jump",
  "Đập trứng mà trứng văng tung tóe lên cả trần bếp. | indoor | {A}:surprise, {PANDA}:laugh",
  "{PANDA} lỡ tay đổ túi bột lên đầu {A}, trắng như bánh bao. | indoor | {PANDA}:surprise, {A}:cry",
  "Chiếc bánh ra lò méo xẹo, nghiêng như tháp nghiêng, nhưng thơm nức. | indoor | {A}:think, {PANDA}:clap",
  "Bánh sụp ngay khi {B} thổi nến, nên ba bạn cầm thìa ăn chung. | indoor | {B}:laugh, {A}:laugh, {PANDA}:laugh")
E("Gấu trúc ăn kiêng: kế hoạch kéo dài đúng nửa ngày", "Ăn kiêng được bao lâu?",
  "Kế hoạch ăn kiêng của Gấu Trúc Bông kéo dài đúng nửa ngày. Bạn từng ăn kiêng mà bỏ cuộc chưa? Thú thật đi nhé!",
  ["#gautruc", "#bepnhatheu"],
  "{PANDA} thề ăn kiêng cả ngày, chỉ được ăn đúng một quả táo. | indoor | {PANDA}:point",
  "Đến trưa, bụng {PANDA} réo ọt ọt to hơn cả tiếng nhạc. | indoor | {PANDA}:cry",
  "{A} cố tình bưng tô phở nóng hổi đi ngang qua nhà bạn. | indoor | {A}:walk, {PANDA}:surprise",
  "{PANDA} quay mặt đi, bịt mũi, nhưng cái bụng cứ gào thét. | indoor | {PANDA}:think, {A}:laugh",
  "Năm giây sau, tô phở sạch bóng, {PANDA} cười hì: mai ăn kiêng! | indoor | {PANDA}:laugh, {A}:laugh")
E("Chỉ còn một ly trà sữa cuối cùng: ai uống?", "Chỉ còn đúng một ly trà sữa!",
  "Nhường qua nhường lại và cái kết ngọt ngào không ai ngờ. Bạn có hay nhường đồ ngon cho bạn thân không? Tag người đó nhé!",
  ["#vuive", "#bepnhatheu"],
  "Quán trà sữa chỉ còn đúng một ly cuối cùng! | street | {A}:surprise, {B}:surprise",
  "{A} và {B} cùng lao tới quầy, tay chạm vào ly cùng lúc. | street | {A}:run, {B}:run",
  "Hai bạn nhường nhau mãi: bạn uống đi, không, bạn uống đi! | street | {A}:talk, {B}:talk",
  "Trong lúc đó, {PANDA} bước tới mua mất ly trà sữa ngay! | street | {PANDA}:walk, {A}:surprise, {B}:surprise",
  "Hai bạn tiu nghỉu, {PANDA} cười hiền, cắm ba ống hút mời cả hai. | street | {PANDA}:laugh, {A}:jump, {B}:jump")
E("Ai ăn vụng bánh quy của Tí Tếu? Thủ phạm không ngờ", "Ai ăn vụng bánh quy của Tí?",
  "Vụn bánh dẫn tới Cún, nhưng thủ phạm thật lại là một người khác. Nhà bạn có thú cưng nào hay ăn vụng không? Bình luận nhé!",
  ["#chocon", "#bepnhatheu"],
  "{A} nướng xong mẻ bánh quy thơm phức rồi đặt lên bàn cho nguội. | indoor | {A}:point",
  "Quay lại, bánh đã biến mất, vụn bánh rơi thành vệt dẫn tới {DOG}. | indoor | {A}:surprise, {DOG}:sit",
  "{DOG} lắc đầu quầy quậy, nhưng mép vẫn dính đầy vụn bánh. | indoor | {DOG}:surprise, {A}:point",
  "{A} nghĩ ra ý hay: đặt một chiếc bánh làm mồi rồi nấp sau rèm. | indoor | {A}:think, {DOG}:sit",
  "Kẻ trộm thật sự là {CAT}, bé đã rắc vụn bánh lên mép {DOG}! | indoor | {CAT}:sit, {DOG}:point, {A}:surprise")
E("Đi siêu thị: giỏ hàng toàn kẹo, về nhà bỗng có kẹo", "Giỏ hàng toàn kẹo, ai dám mua?",
  "Đi siêu thị với bạn thân, người lấy kẹo, người bỏ rau, cuối cùng ai cũng có kẹo. Bạn thuộc kiểu nào? Bình luận nhé!",
  ["#vuive", "#bepnhatheu"],
  "Sắp thi nấu ăn, {A} và {B} kéo nhau đi siêu thị mua đồ. | street | {A}:walk, {B}:walk",
  "{A} cứ thấy kẹo là ném ngay vào giỏ, còn {B} đọc danh sách. | street | {A}:jump, {B}:talk",
  "{PIG} đẩy xe ngang qua, giỏ chất cao như núi toàn thịt và kem. | street | {PIG}:walk, {A}:surprise",
  "{B} lặng lẽ lấy kẹo ra, thay bằng rau, {A} ôm đầu kêu trời. | street | {B}:point, {A}:cry",
  "Về nhà, {B} móc ra túi kẹo giấu sẵn: phần thưởng cho bạn thân! | indoor | {B}:laugh, {A}:jump")
E("Món canh bí truyền có cả kẹo: nhìn sợ mà ăn mê", "Canh gì mà có cả kẹo bên trong?",
  "Món canh bí truyền nhìn thì sợ mà ăn thì mê. Bạn có dám ăn thử không? Bình luận nhé!",
  ["#gautruc", "#bepnhatheu"],
  "{PANDA} tuyên bố sẽ nấu món canh bí truyền của gia đình. | indoor | {PANDA}:talk",
  "{PANDA} thả vào nồi đủ thứ: táo, cà rốt, trứng và cả kẹo! | indoor | {PANDA}:jump",
  "{A} và {B} nhìn nồi canh sủi bọt tím, run lẩy bẩy lùi lại. | indoor | {A}:surprise, {B}:cry, {PANDA}:laugh",
  "Hai bạn nhắm mắt, nếm thử một thìa thật nhỏ. | indoor | {A}:think, {B}:think",
  "Bất ngờ, canh ngon tuyệt, và hai bạn xin thêm bát thứ ba! | indoor | {A}:laugh, {B}:laugh, {PANDA}:clap")
E("Bụi cây trước nhà Tếu biết hắt xì: ai ở trong đó?", "Bụi cây trước nhà biết hắt xì!",
  "Đêm trước cuộc thi, một bụi cây lạ đứng im ngay trước cửa sổ. Bạn đoán trong bụi cây là ai? Bình luận nhé!",
  ["#bian", "#bepnhatheu"],
  "Đêm trước cuộc thi, {A} luyện công thức bên cửa sổ đến tận khuya. | night | {A}:talk",
  "Ngoài kia có bụi cây lạ, cứ rung rinh mỗi khi {A} nói. | night | {A}:talk",
  "{A} rón rén bước ra, bụi cây lùi một bước, rồi lùi thêm bước nữa. | night | {A}:walk",
  "Bụi cây hắt xì một cái, lá bay tứ tung, lộ ra {FOX} đang cầm sổ. | night | {A}:point, {FOX}:surprise",
  "Cáo đỏ mặt: mình chỉ học hỏi thôi mà! Hai bạn cùng nấu thử đến sáng. | night | {FOX}:talk, {A}:laugh")
E("Cuộc thi nấu ăn khu phố: nhầm muối với đường vẫn thắng", "Nhầm muối với đường mà vẫn thắng?",
  "Rắc nhầm muối thay đường mà vẫn thắng giải sáng tạo. Bạn có từng nấu nhầm mà ra món ngon bất ngờ chưa? Kể nhé!",
  ["#bepnhatheu", "#haihuoc"],
  "Cuộc thi nấu ăn bắt đầu, {PIG} làm giám khảo, ai cũng hồi hộp. | park | {PIG}:point, {A}:think, {FOX}:think",
  "{A} hấp tấp rắc nhầm cả muỗng muối vào bánh thay vì đường! | park | {A}:surprise, {FOX}:surprise",
  "{PIG} cắn một miếng bánh, mắt tròn xoe, cả sân im phăng phắc. | park | {PIG}:surprise, {A}:cry",
  "Bất ngờ, {PIG} reo lên: vị mặn ngọt lạ miệng, quá độc đáo! | park | {PIG}:laugh, {A}:surprise",
  "{A} nhận giải, thì {DOG} chạy tới hét: Mèo Mướp mất tích rồi! | park | {A}:jump, {DOG}:run, {PIG}:surprise")

# ============================== Mạch 4: Biệt đội thú cưng ==============================
E("Mèo Mướp mất tích giữa ban ngày: cả xóm đi tìm", "Mèo Mướp mất tích giữa ban ngày!",
  "Cả xóm tìm mèo khắp nơi, ai ngờ mèo nằm ngay chỗ không ai nghĩ tới. Bạn đoán Mèo Mướp đang ở đâu? Bình luận nhé!",
  ["#meocon", "#thucung"],
  "Cả nhóm đi tìm {CAT} khắp nơi mà chẳng thấy bóng dáng đâu. | park | {A}:walk, {DOG}:walk",
  "{DOG} đánh hơi rồi dẫn cả nhóm chạy vòng quanh công viên. | park | {DOG}:run, {A}:run",
  "{RABBIT} tìm thấy dấu chân mèo đi vào cái hộp giấy to. | park | {RABBIT}:point, {DOG}:surprise",
  "Mở hộp ra, {CAT} đang ngủ say, trên bụng còn nửa cái bánh. | park | {CAT}:sit, {RABBIT}:surprise, {DOG}:surprise",
  "{DOG} hô: từ nay ta lập Biệt đội thú cưng! {CAT} ngáp: để mai nhé. | park | {DOG}:jump, {CAT}:sit, {RABBIT}:clap")
E("Cún nhặt bóng về cả giày lẫn mũ: của ai đây?", "Ném bóng, Cún nhặt về cái mũ?",
  "Ném bóng một đằng, Cún nhặt về một nẻo, mà lại đúng đồ của bác bảo vệ. Thú cưng nhà bạn có hay mang đồ lạ về không? Kể nhé!",
  ["#chocon", "#thucung"],
  "Biệt đội tập luyện đầu tiên: {A} ném quả bóng thật xa cho {DOG}. | park | {A}:jump, {DOG}:run",
  "{DOG} chạy vút đi rồi quay về, ngậm trong miệng một chiếc giày! | park | {DOG}:run, {A}:surprise",
  "Lần hai, {DOG} lại mang về một chiếc mũ cũ kỹ. | park | {DOG}:jump, {A}:think",
  "{BV} chạy tới, chỉ tay: mũ và giày đó là của bác! | park | {BV}:run, {A}:surprise, {DOG}:sit",
  "{BV} bật cười vì tìm mãi mới thấy, bèn thưởng {DOG} một cái ôm. | park | {BV}:laugh, {DOG}:jump, {A}:laugh")
E("Vườn cà rốt của Thỏ: ai lén cắm củ cà rốt giữa đêm?", "Cà rốt mọc sau đúng một đêm?",
  "Một củ cà rốt mọc sau một đêm và người bạn bí mật đứng sau. Bạn từng làm điều gì bí mật để bạn mình vui chưa? Kể nhé!",
  ["#thocon", "#thucung"],
  "{RABBIT} gieo hạt rồi ngày nào cũng tưới nước và hát cho cây nghe. | park | {RABBIT}:sit",
  "Một tuần trôi qua, mặt đất vẫn trơ trọi, không có lấy một cái mầm. | park | {RABBIT}:think",
  "{RABBIT} buồn thiu ngồi một mình, nghĩ chắc hạt giống bị hỏng. | park | {RABBIT}:cry",
  "Đêm đó, {CAT} lén cắm một củ cà rốt to tướng xuống đất. | night | {CAT}:walk",
  "Sáng ra {RABBIT} reo lên mừng rỡ, còn {CAT} nằm ngáp cười thầm. | park | {RABBIT}:jump, {CAT}:sit")
E("Cuộc thi chạy: Mèo lười đi đường tắt qua mái nhà", "Mèo lười chạy thi mà vẫn thắng?",
  "Lười nhưng thông minh, Mèo Mướp thắng cuộc đua bằng cách không ai ngờ. Nhà bạn có bé mèo lười nào không? Bình luận nhé!",
  ["#meocon", "#thachthuc"],
  "{DOG} rủ {CAT} chạy thi đến gốc cây bên kia công viên. | park | {DOG}:jump, {CAT}:sit | {DOG}: Thi không?",
  "{CAT} nằm dài ngáp ngủ, còn {DOG} chạy hết tốc lực về phía gốc cây. | park | {CAT}:sit, {DOG}:run",
  "{DOG} thở hổn hển, chạy mãi mà con đường như dài thêm. | park | {DOG}:run",
  "Đến nơi, {DOG} chết sững: {CAT} đã ngồi chờ ở đó từ bao giờ! | park | {DOG}:surprise, {CAT}:sit",
  "Hóa ra {CAT} đi đường tắt qua mái nhà, còn kịp ngủ thêm một giấc. | park | {CAT}:laugh, {DOG}:cry")
E("Mèo canh bể cá suốt đêm: bí mật bất ngờ", "Mèo canh bể cá suốt đêm vì sao?",
  "Ai cũng tưởng mèo rình ăn cá, hóa ra mèo đang bảo vệ cá. Thú cưng nhà bạn có thân với nhau không? Bình luận nhé!",
  ["#meocon", "#thucung"],
  "Nhà {A} mới nuôi một chú cá cảnh bé xíu trong bể kính. | indoor | {A}:point",
  "{CAT} ngồi nhìn bể cá cả ngày, mắt không chớp. | indoor | {CAT}:sit, {A}:think",
  "{A} lo lắng dặn: không được ăn bạn cá, nghe chưa? | indoor | {A}:talk, {CAT}:sit | {A}: Không được ăn nhé!",
  "Nửa đêm, {A} rón rén xuống xem, thấy {CAT} canh bể, đuôi dựng đứng. | night | {A}:walk, {CAT}:sit",
  "Hóa ra {CAT} chặn {MOUSE}, kẻ định nhảy vào bể cá tắm giữa đêm. | night | {CAT}:sit, {MOUSE}:jump, {A}:laugh")
E("Cún Vàng sợ tắm: trốn dưới gầm giường và cái kết ngập bọt", "Cún trốn tắm dưới gầm giường!",
  "Tắm cho cún là một cuộc chiến thật sự, và bọt xà phòng thắng. Nhà bạn có bé nào sợ tắm không? Kể mình nghe nhé!",
  ["#chocon", "#thucung"],
  "Đến giờ tắm rồi, nhưng {DOG} đã biến mất tăm. | indoor | {DOG}:run",
  "{A} tìm khắp nhà, cuối cùng thấy {DOG} nấp dưới gầm giường. | indoor | {A}:point, {DOG}:sit",
  "{MOUSE} thì thầm vào tai {DOG}: tắm bọt thơm mềm như mây ấy mà! | indoor | {MOUSE}:talk, {DOG}:think",
  "{DOG} tò mò chui ra, nhảy ùm vào chậu đầy bọt xà phòng. | indoor | {DOG}:jump, {A}:laugh",
  "Bọt tràn khắp phòng, {A} và {MOUSE} chìm nghỉm, chỉ còn {DOG} cười toe. | indoor | {A}:surprise, {MOUSE}:surprise, {DOG}:laugh")
E("Gấu trúc trông thú cưng một buổi: ai mới là bé ngoan?", "Trông thú cưng một buổi thôi mà!",
  "Trông thú cưng giúp bạn một buổi mà như trải qua một trận chiến. Bạn từng trông thú cưng giúp ai chưa? Kể nhé!",
  ["#thucung", "#gautruc"],
  "{A} đi vắng nên nhờ {PANDA} trông {CAT} và {DOG} một buổi. | indoor | {A}:wave, {PANDA}:talk",
  "Vừa quay đi, hai bé đã đuổi nhau chạy khắp phòng, đồ đạc đổ loảng xoảng. | indoor | {CAT}:run, {DOG}:run, {PANDA}:surprise",
  "{PANDA} lao vào can ngăn, trượt chân ngã nhào giữa đống gối. | indoor | {PANDA}:fall, {CAT}:surprise",
  "{PANDA} nghĩ ra cách: kể chuyện cổ tích ru cả hai ngủ. | indoor | {PANDA}:think, {CAT}:sit, {DOG}:sit",
  "{A} về tới, thấy cả ba ngủ khò khò, {PANDA} ngáy to nhất! | indoor | {A}:surprise, {PANDA}:sit, {DOG}:sit")
E("Thám tử Thỏ Bông phá án: khúc xương của Cún biến mất", "Khúc xương biến mất, ai là thủ phạm?",
  "Thám tử Thỏ Bông phá vụ án thứ hai và thủ phạm là người không ai ngờ tới. Bạn đoán ra chưa? Bình luận nhé!",
  ["#thocon", "#bian"],
  "{DOG} làm mất khúc xương yêu thích, buồn thiu cả buổi sáng. | park | {DOG}:cry",
  "{RABBIT} đeo kính lúp, tuyên bố sẽ phá án trước buổi trưa. | park | {RABBIT}:point, {DOG}:surprise",
  "{RABBIT} lần theo dấu chân, đi thẳng tới bụi cây rậm. | park | {RABBIT}:walk, {DOG}:walk",
  "Trong bụi cây chỉ có {CAT} đang ngủ, cái bụng căng tròn. | park | {CAT}:sit, {RABBIT}:think",
  "{RABBIT} đào gốc cây lên, thấy khúc xương nằm đó, {DOG} tự chôn hôm qua! | park | {RABBIT}:point, {DOG}:laugh")
E("Biệt đội cứu mèo: cứu người nhiều hơn cứu mèo", "Cứu mèo mà người lại kẹt!",
  "Đi cứu mèo mà chính mình cũng cần được cứu. Bạn từng giải cứu thú cưng nào chưa? Kể mình nghe nhé!",
  ["#meocon", "#thucung"],
  "{CAT} trèo lên cây cao rồi run lẩy bẩy, không dám xuống. | park | {CAT}:cry",
  "{DOG} sủa vang trời, gọi cả biệt đội chạy tới cứu. | park | {DOG}:jump, {CAT}:cry",
  "{A} trèo lên cứu bạn, nhưng ôm cành rồi kẹt cứng luôn. | park | {A}:cry, {CAT}:surprise",
  "{PANDA} ôm gốc cây rung thật mạnh, lá bay mù mịt. | park | {PANDA}:jump, {A}:surprise",
  "{CAT} nhảy xuống nhẹ tênh, còn {A} rơi bịch vào đống lá. | park | {CAT}:jump, {A}:fall")
E("Lâu đài cát của Biệt đội và chiếc chai bí ẩn", "Lâu đài cát khổng lồ của biệt đội!",
  "Một lâu đài cát, một con sóng lớn và một chiếc chai thư bí ẩn. Bạn đoán thư viết gì? Bình luận nhé!",
  ["#vuive", "#thucung"],
  "Cả biệt đội rủ nhau ra biển xây một lâu đài cát khổng lồ. | beach | {DOG}:jump, {RABBIT}:walk, {CAT}:sit",
  "{DOG} đào hào, {RABBIT} dựng tháp, còn {CAT} nằm phơi nắng trên cát. | beach | {DOG}:run, {RABBIT}:walk, {CAT}:sit",
  "Lâu đài vừa xong thì một con sóng lớn ập vào, làm {DOG} giật mình. | beach | {DOG}:surprise, {RABBIT}:surprise",
  "Sóng rút đi, lâu đài vẫn đứng vững nhờ bức tường {CAT} lén đắp. | beach | {CAT}:laugh, {DOG}:surprise, {RABBIT}:clap",
  "{DOG} nhặt được chai thủy tinh có lá thư: mùa đông sắp đến, hãy chuẩn bị! | beach | {DOG}:surprise, {RABBIT}:think")

# ============================== Mạch 5: Mùa đông đến ==============================
E("Một chiếc ô tí xíu cho ba người: làm sao đây?", "Một chiếc ô, ba người, làm sao?",
  "Trời mưa chỉ có một chiếc ô nhỏ xíu, nhường nhau mãi rồi cùng ướt. Bạn có người bạn nào hay nhường bạn như vậy không? Tag nhé!",
  ["#vuive", "#muado"],
  "Mưa trút ào ào, {A} và {B} chỉ có một chiếc ô tí xíu. | rain | {A}:surprise, {B}:surprise",
  "Hai bạn nhường nhau mãi: bạn che đi, không, bạn che đi! | rain | {A}:talk, {B}:talk",
  "Cuối cùng cả hai chen chung, mỗi người ướt một bên vai. | rain | {A}:laugh, {B}:laugh",
  "{PANDA} đi qua, giơ lá sen to bằng cái bàn che cho hai bạn. | rain | {PANDA}:wave, {A}:surprise, {B}:surprise",
  "Ba bạn hát vang dưới lá sen, mà gió lạnh đầu mùa đông đã tới. | rain | {A}:dance, {B}:dance, {PANDA}:dance")
E("Chiếc ủng biến thành thuyền: vũng nước to như cái ao", "Chiếc ủng biến thành thuyền!",
  "Nhảy qua vũng nước tưởng dễ mà khó, nhưng chiếc ủng lại thành thuyền. Hồi nhỏ bạn có hay nghịch nước mưa không? Bình luận nhé!",
  ["#haihuoc", "#muado"],
  "Sau cơn mưa, trên đường có một vũng nước to như cái ao. | rain | {A}:point",
  "{A} lấy đà nhảy qua vũng nước, nhưng ngắn một đoạn nên rơi tõm. | rain | {A}:fall",
  "Chiếc ủng văng ra, trôi lềnh bềnh như một chiếc thuyền. | rain | {A}:surprise",
  "{MOUSE} nhảy tót lên ủng, cầm chiếc lá làm mái chèo. | rain | {MOUSE}:jump, {A}:surprise | {MOUSE}: Khởi hành!",
  "{DOG} nhảy ùm xuống đẩy thuyền, cả xóm đứng xem mà cười vang. | rain | {DOG}:jump, {MOUSE}:laugh, {A}:laugh")
E("Người tuyết lạ xuất hiện trong đêm: ai đắp vậy?", "Sáng ra, người tuyết lạ đứng trước ngõ!",
  "Một người tuyết mũ đỏ xuất hiện trong đêm mà không ai đắp. Bạn đoán ai là thủ phạm? Bình luận nhé!",
  ["#bian", "#muadong"],
  "Sáng ra, tuyết rơi trắng xóa, và đầu ngõ có người tuyết lạ hoắc. | winter | {A}:surprise",
  "{A} và {B} tròn mắt nhìn nhau: không ai trong xóm đã đắp cả! | winter | {A}:surprise, {B}:surprise",
  "{B} sờ thử, người tuyết cao hơn đầu và đội một cái mũ len đỏ. | winter | {B}:point, {A}:think",
  "Hai bạn tìm dấu chân quanh đó, chỉ thấy một vệt bánh xe dài. | winter | {A}:think, {B}:think",
  "Đến chiều, người tuyết bỗng biến mất, chỉ còn lại chiếc mũ len đỏ. | winter | {A}:surprise, {B}:cry")
E("Mặc năm cái áo khoác: trong túi áo có gì kêu chút chít?", "Mặc năm cái áo, trong túi có gì?",
  "Trời lạnh là phải mặc thật nhiều áo, và có người còn ở nhờ trong túi áo. Bạn sợ lạnh đến mức nào? Bình luận nhé!",
  ["#gautruc", "#muadong"],
  "Trời lạnh cóng, {PANDA} mặc năm cái áo khoác chồng lên nhau. | winter | {PANDA}:walk",
  "{PANDA} tròn như cái bánh bao, đi lạch bạch như một chú vịt. | winter | {PANDA}:walk, {A}:laugh",
  "{A} rủ chơi đuổi bắt cho ấm người, {PANDA} cố đuổi theo. | winter | {A}:run, {PANDA}:run",
  "{PANDA} ngã lăn trên tuyết, và từ túi áo có tiếng kêu chút chít. | winter | {PANDA}:fall, {A}:surprise",
  "{MOUSE} thò đầu ra, xin ở nhờ vì túi áo ấm nhất xóm! | winter | {MOUSE}:talk, {PANDA}:surprise, {A}:laugh")
E("Mũi người tuyết lại biến mất: thủ phạm là Thỏ", "Cà rốt làm mũi lại biến mất!",
  "Đắp người tuyết xong thì cái mũi cà rốt biến mất, nhưng sáng hôm sau lại có mũi mới. Bạn đoán ra chưa? Bình luận nhé!",
  ["#thocon", "#muadong"],
  "Tuyết lại rơi, {A} và {B} đắp người tuyết thật to ở đầu ngõ. | winter | {A}:jump, {B}:clap",
  "{B} gắn củ cà rốt làm mũi, {A} choàng thêm chiếc khăn đỏ. | winter | {B}:point, {A}:clap",
  "Chớp mắt một cái, cà rốt biến mất, người tuyết trơ cái mặt phẳng. | winter | {A}:surprise, {B}:surprise",
  "Hóa ra {RABBIT} đứng sau gốc cây, đang nhai cà rốt rôm rốp. | winter | {RABBIT}:laugh, {B}:cry",
  "Sáng hôm sau, người tuyết lại có mũi mới, nhưng chẳng ai thấy ai đắp! | winter | {A}:surprise, {B}:surprise")
E("Trận ném tuyết: quả cầu tuyết lăn ngược đè người nặn", "Ném tuyết mà tự đè mình!",
  "Trận ném tuyết có cái kết không ai ngờ. Bạn muốn chơi ném tuyết một lần không? Tag người bạn muốn rủ nhé!",
  ["#haihuoc", "#muadong"],
  "{A}, {B} và {PANDA} chia phe, rủ nhau ném tuyết cho vui. | winter | {A}:talk, {B}:talk, {PANDA}:jump",
  "{A} ném trúng mũi {PANDA}, cả nhóm cười ầm lên. | winter | {A}:point, {PANDA}:surprise, {B}:laugh",
  "{PANDA} nặn một quả cầu tuyết to bằng cả cái xe để trả đũa. | winter | {PANDA}:think",
  "Chưa kịp ném, quả cầu lăn ngược xuống dốc, đè ngay lên {PANDA}. | winter | {PANDA}:fall, {A}:surprise",
  "Hai bạn đào {PANDA} ra, cả ba nằm dài trên tuyết cười mãi. | winter | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Nước mắt Mít Ướt đóng băng thành trà sữa đá", "Mít Ướt khóc ra cột băng?!",
  "Nước mắt rơi xuống đóng băng thành đá, và có ngay ly trà sữa đá giữa mùa đông. Bạn thích uống gì vào mùa lạnh? Bình luận nhé!",
  ["#vuive", "#muadong"],
  "Sáng lạnh cóng, {A} pha một ly trà sữa nóng hổi, khói bay nghi ngút. | indoor | {A}:talk",
  "Tiếng gõ cửa vang lên, là {B} đứng ngoài run bần bật. | indoor | {B}:cry, {A}:surprise",
  "{A} đưa ly trà sữa cho bạn, {B} cảm động khóc òa. | indoor | {A}:wave, {B}:cry",
  "Nước mắt {B} rơi xuống liền đóng băng, thành hai cột băng nhỏ xíu. | indoor | {B}:cry, {A}:surprise",
  "{A} bẻ cột băng bỏ vào ly: có trà sữa đá rồi, cười ngất! | indoor | {A}:laugh, {B}:laugh")
E("Một cái hắt xì làm bay cả tô cháo lên trần nhà", "Hắt xì một cái, tô cháo bay lên trời!",
  "Một cái hắt xì làm bay cả tô cháo, và màn cứu nguy đội cháo như đội mũ. Bạn hay bị cảm vào mùa lạnh không? Giữ ấm nhé!",
  ["#haihuoc", "#muadong"],
  "{B} bị cảm lạnh, nằm trên giường mà cứ hắt xì liên hồi. | indoor | {B}:sit",
  "{PIG} bưng tô cháo nóng sang thăm, bước thật khẽ để không đổ. | indoor | {PIG}:walk, {B}:sit",
  "{B} hắt xì một phát, tô cháo bay vọt lên trần nhà! | indoor | {B}:surprise, {PIG}:surprise",
  "{A} xông vào, nhanh tay hứng lấy, cháo úp thẳng lên đầu như cái mũ. | indoor | {A}:jump, {B}:surprise",
  "{A} đội tô cháo như chiếc mũ, {B} vỗ tay rồi lại hắt xì. | indoor | {A}:dance, {B}:clap, {PIG}:laugh")
E("Gấu trúc ngủ đông: 10 phút sau đói meo, nửa đêm thấy người tuyết", "Ngủ đông xong, ai đi ngoài cửa sổ?",
  "Kế hoạch ngủ đông kéo dài đúng mười phút, nhưng nửa đêm lại thấy người tuyết đi bộ. Bạn có tin không? Bình luận nhé!",
  ["#gautruc", "#bian"],
  "Lạnh quá, {PANDA} tuyên bố ngủ đông cả mùa như họ hàng nhà gấu. | indoor | {PANDA}:talk",
  "Chuẩn bị xong giỏ táo, {PANDA} kéo chăn kín mít, ngủ ngay. | indoor | {PANDA}:sit",
  "Mười phút sau, bụng réo ọt ọt, {PANDA} mở mắt: đói quá! | indoor | {PANDA}:cry",
  "{PANDA} ăn sạch giỏ táo, rồi lại nằm xuống ngủ tiếp. | indoor | {PANDA}:sit",
  "Nửa đêm, {PANDA} tỉnh giấc, thấy người tuyết mũ đỏ đi ngang cửa sổ! | night | {PANDA}:surprise")
E("Bí mật người tuyết: bóng trắng kéo xe giữa đêm là ai?", "Người tuyết biết đi: sự thật là gì?",
  "Bí mật người tuyết được phơi bày và người đứng sau khiến ai cũng cảm động. Bạn đoán đúng chưa? Bình luận nhé!",
  ["#bian", "#muadong"],
  "Suốt đêm, {A} và {B} nấp sau gốc cây để canh người tuyết. | night | {A}:sit, {B}:sit",
  "Gần sáng, một bóng trắng kéo chiếc xe trượt chở người tuyết mới đến. | night | {A}:surprise, {B}:surprise",
  "Bóng trắng vấp ngã, tấm khăn rơi ra: hóa ra là {NOI}! | night | {NOI}:fall, {A}:surprise, {B}:surprise",
  "{NOI} gãi đầu: ông không ngủ được, nên đắp người tuyết tặng các cháu. | night | {NOI}:talk, {A}:surprise",
  "Cả ba đắp thêm một người tuyết, {NOI} thì thầm: còn một bí mật nữa. | winter | {NOI}:talk, {A}:jump, {B}:jump")

# ============================== Mạch 6: Chờ Noel và cuối năm ==============================
E("Lá thư xin quà Noel: ba tờ toàn kẹo, cuối cùng chỉ còn một dòng", "Xin quà Noel: ba tờ giấy toàn kẹo?",
  "Lá thư xin quà Noel ban đầu toàn kẹo, cuối cùng chỉ còn một điều ước. Năm nay bạn xin ông già Noel điều gì? Bình luận nhé!",
  ["#vuive", "#noel"],
  "Gần Noel, {A} ngồi viết thư xin quà, danh sách dài đến ba tờ giấy. | indoor | {A}:talk",
  "{B} đọc trộm rồi cười ngất: toàn là kẹo với kẹo thôi à! | indoor | {B}:laugh, {A}:surprise | {B}: Toàn kẹo!",
  "{A} đỏ mặt, xé hết ba tờ, cặm cụi viết lại đúng một dòng. | indoor | {A}:think, {B}:think",
  "Dòng chữ ghi: xin cho Ông Nội thật khỏe, và bạn bè luôn vui. | indoor | {A}:laugh, {B}:clap",
  "Ngoài cửa, {NOI} nghe lỏm, lén lau nước mắt rồi mỉm cười. | indoor | {NOI}:cry")
E("Cây thông Noel bỗng trơ trụi: Hổ Con đã làm gì?", "Cây thông Noel bỗng trơ trụi!",
  "Cây thông Noel vừa trang trí xong đã trơ trụi, và Hổ Con có cách đền rất dễ thương. Nhà bạn đã trang trí Noel chưa? Khoe mình nhé!",
  ["#vuive", "#noel"],
  "Gần Noel, cả nhóm trang trí cây thông giữa phố, treo đầy kẹo và bánh quy. | winter | {A}:jump, {B}:clap, {PANDA}:jump",
  "{A} trèo thang gắn ngôi sao lên đỉnh, {PANDA} giữ thang bên dưới. | winter | {A}:point, {PANDA}:sit",
  "{TIGER} ghé qua, ngửi ngửi rồi lén ăn hết kẹo quanh cây. | winter | {TIGER}:walk, {PANDA}:surprise",
  "Thang lung lay vì {PANDA} mải ngó, {A} ngã nhào xuống đống tuyết. | winter | {A}:fall, {PANDA}:surprise",
  "Cây trụi lủi, nên {TIGER} xin lỗi, nướng bánh quy treo thay cho kẹo. | winter | {TIGER}:laugh, {A}:clap, {PANDA}:clap")
E("Món quà bí mật: bốc thăm trúng tên bạn tham ăn", "Bốc thăm tặng quà: tặng gì đây?",
  "Món quà Noel tự tay làm luôn là món quà quý nhất. Bạn thích quà mua hay quà tự làm? Bình luận nhé!",
  ["#vuive", "#noel"],
  "Bốc thăm quà bí mật xong, {A} tá hỏa vì trúng tên {PANDA}! | indoor | {A}:surprise, {B}:laugh",
  "{A} nghĩ mãi không ra, vì quà ăn thì hết ngay. | indoor | {A}:think, {B}:laugh",
  "Bỗng {A} nghĩ ra ý hay, cắm cúi vẽ suốt đêm không ngừng. | indoor | {A}:jump",
  "{PANDA} mở hộp quà, bên trong là bức tranh cả nhóm đang cười. | indoor | {PANDA}:surprise, {A}:clap",
  "{PANDA} ôm chặt bức tranh mà khóc: quà quý nhất đời mình! | indoor | {PANDA}:cry, {A}:laugh")
E("Cáo lẻn vào nhà đêm Noel để lấy quà: thấy tên mình trên hộp", "Cáo định trộm quà Noel, nhưng...",
  "Cáo lẻn vào nhà đêm Noel, nhưng một hộp quà nhỏ làm Cáo bật khóc. Bạn đoán bên trong hộp có gì? Bình luận nhé!",
  ["#noel", "#baihoc"],
  "Cáo nghĩ chẳng ai tặng quà cho mình, nên rón rén lẻn vào nhà {A}. | night | {FOX}:walk",
  "Cáo lật từng hộp quà lên xem, hộp nào cũng ghi tên một người. | night | {FOX}:think",
  "Cuối cùng Cáo thấy một hộp nhỏ, ghi tên Cáo bằng nét chữ nắn nót! | night | {FOX}:surprise",
  "{FOX} mở ra, bên trong là chiếc khăn len và một lá thư mời dự tiệc. | night | {FOX}:surprise",
  "Sáng ra, {A} thấy tờ giấy trên bàn học: Cáo đã đổi tính rồi! | indoor | {A}:laugh, {FOX}:wave")
E("Đêm Giáng sinh: ông già Noel kẹt cứng ngoài cửa sổ", "Ông già Noel kẹt ngoài cửa sổ!",
  "Thức cả đêm chờ ông già Noel, và một bí mật rất ngọt ngào lộ ra. Đêm Noel bạn có thức khuya không? Bình luận nhé!",
  ["#vuive", "#noel"],
  "Đêm Giáng sinh, {A} quyết thức khuya để gặp ông già Noel. | night | {A}:sit",
  "{A} ngồi canh bên cửa sổ, mắt díp lại vì buồn ngủ. | night | {A}:sit",
  "Bỗng có tiếng ì ạch ngoài cửa sổ: một bóng đỏ đang kẹt cứng! | night | {A}:surprise",
  "{A} kéo ông vào, bộ râu rơi ra, hóa ra là {NOI}! | night | {A}:surprise, {NOI}:laugh",
  "{A} ôm chầm lấy ông, hứa giữ bí mật mãi mãi. | night | {A}:laugh, {NOI}:laugh")
E("Dọn nhà cuối năm: dọn mãi mà phòng càng bừa hơn", "Dọn phòng mà càng bừa hơn!",
  "Dọn nhà cuối năm mà tìm thấy đồ chơi cũ thì coi như xong, và còn một cuốn album bí ẩn. Bạn đã dọn nhà đón năm mới chưa? Kể nhé!",
  ["#vuive", "#cuoinam"],
  "Cuối năm, {A} quyết dọn căn phòng bừa bộn như bãi chiến trường. | indoor | {A}:talk",
  "Dưới gầm giường, {A} tìm thấy cả đống đồ chơi cũ và một cuốn album. | indoor | {A}:surprise",
  "Thay vì dọn, {A} ngồi chơi lại từng món suốt cả buổi chiều. | indoor | {A}:sit",
  "{B} sang rủ đi chơi, thấy phòng bừa hơn lúc trước liền kêu lên. | indoor | {B}:surprise, {A}:laugh",
  "Hai bạn xắn tay dọn chung, mười phút là xong, chỉ còn cuốn album chưa mở. | indoor | {A}:jump, {B}:jump")
E("Kế hoạch năm mới: hăng hái được đúng hai ngày", "Hứa dậy sớm tập thể dục, được mấy ngày?",
  "Kế hoạch năm mới hăng hái được đúng hai ngày. Năm mới bạn có kế hoạch gì? Bình luận để mình cùng cố gắng nhé!",
  ["#vuive", "#cuoinam"],
  "{A} hứa năm mới sẽ dậy sớm tập thể dục mỗi ngày. | indoor | {A}:point",
  "Ngày đầu, {A} dậy từ năm giờ, nâng tạ hăng hái như lực sĩ. | indoor | {A}:jump",
  "Ngày thứ hai, {A} dậy lúc bảy giờ, nâng được đúng ba cái. | indoor | {A}:sit",
  "Ngày thứ ba, báo thức reo mãi mà {A} vẫn ngáy khò khò. | indoor | {A}:sit",
  "{A} tự an ủi: ít nhất mình đã bắt đầu, vậy là giỏi rồi! | indoor | {A}:laugh")
E("Đếm ngược năm mới: gấu trúc hét nhầm câu chúc", "Đếm ngược mà lại ngủ quên?",
  "Chờ mãi đến giây phút đếm ngược thì lại ngủ gật và hét nhầm câu chúc. Bạn đón năm mới ở đâu? Bình luận nhé!",
  ["#vuive", "#cuoinam"],
  "Đêm cuối năm, cả nhóm hẹn nhau ra công viên đếm ngược. | night | {A}:walk, {B}:walk, {PANDA}:walk",
  "{PANDA} mang theo cả giỏ táo để ăn cho đỡ buồn chán. | night | {PANDA}:jump, {A}:laugh",
  "Chờ mãi, {PANDA} ăn sạch giỏ táo rồi ngủ gục lúc nào không hay. | night | {PANDA}:sit, {B}:point",
  "Mười, chín, tám! {A} và {B} hò reo, pháo hoa nổ rực trời! | night | {A}:jump, {B}:jump",
  "{PANDA} giật mình bật dậy hét: chúc ngủ ngon cả nhà nhé! | night | {PANDA}:surprise, {A}:laugh, {B}:laugh")
E("Cuốn album cũ: tấm ảnh đầu tiên là cái thùng khổng lồ", "Cuốn album cũ giấu bí mật gì?",
  "Lật lại ảnh cũ mới thấy cả nhóm đã thân nhau đến thế. Bạn muốn cảm ơn người bạn nào trong năm qua? Tag người đó nhé!",
  ["#vuive", "#cuoinam"],
  "{A} mở cuốn album tìm thấy hôm dọn nhà, cả nhóm xúm lại xem. | indoor | {A}:sit, {B}:walk, {PANDA}:walk",
  "Tấm này {PANDA} ngủ gật, tấm kia {B} khóc nhè, ai cũng vui. | indoor | {A}:laugh, {B}:laugh, {PANDA}:laugh",
  "Tấm đầu tiên là cái thùng khổng lồ ngày {PANDA} chuyển tới! | indoor | {PANDA}:surprise, {A}:point",
  "{B} rưng rưng vì nhận ra cả nhóm đã thân nhau từ lúc nào. | indoor | {B}:cry, {A}:think",
  "Cả nhóm ôm nhau thật chặt, hứa năm sau còn nhiều kỷ niệm hơn nữa. | indoor | {A}:clap, {B}:clap, {PANDA}:clap")
E("Hẹn gặp Mùa 2: cái thùng bí ẩn lại xuất hiện", "Cái thùng bí ẩn lại xuất hiện!",
  "Mùa 1 khép lại bằng một cái thùng lắc lư y hệt ngày đầu. Bạn đoán ai đang ở trong đó? Bình luận dự đoán của bạn nhé!",
  ["#vuive", "#mua2"],
  "Một năm vui nhộn sắp khép lại, cả nhóm đứng ngắm khu phố thân quen. | street | {A}:wave, {B}:idle, {PANDA}:idle",
  "Bỗng một chiếc xe tải dừng đầu ngõ, y hệt ngày {PANDA} chuyển tới. | street | {A}:surprise, {B}:surprise, {PANDA}:surprise",
  "Từ xe, một cái thùng khổng lồ lăn xuống và tự rung lắc bần bật! | street | {A}:surprise, {B}:cry",
  "{PANDA} thì thầm: ơ, thùng này còn to hơn thùng của mình! | street | {PANDA}:talk, {A}:point, {B}:cry",
  "Nắp thùng hé mở, một đôi mắt to lấp lánh nhìn ra. Hẹn Mùa 2! | street | {A}:wave, {B}:wave, {PANDA}:wave")


# ============================== MÙA 2 (tập 61 trở đi) ==============================
# Ba mạch mới, tập nào cũng có hook, rắc rối nhỏ, leo thang, twist và cú treo dẫn sang tập sau.
#  7. Hổ Con chuyển đến  – trong cái thùng bí ẩn là Hổ Con đói meo; cả xóm giúp bạn mới hòa nhập; kết bằng tiếng gõ cửa lúc nửa đêm.
#  8. Tết đến rồi        – dọn nhà, chợ hoa, bánh chưng, lì xì, múa lân, giao thừa; kết bằng bức thư lạ.
#  9. Xuân rộn ràng      – thả diều, hội chợ xuân, picnic, mưa xuân, vẽ tranh; kết bằng bưu kiện của Ông Nội.
ARCS += [(61, "Hổ Con chuyển đến"), (71, "Tết đến rồi"), (81, "Xuân rộn ràng")]
SEASONS = [(1, "Mùa 1: Khu phố vui nhộn"), (61, "Mùa 2: Hổ Con và mùa Tết")]


def season_of(n):
    return [name for start, name in SEASONS if start <= n][-1]


# ---------------------------- Mạch 7: Hổ Con chuyển đến ----------------------------
E("Mở cái thùng bí ẩn: bên trong là ai vậy?", "Trong thùng bí ẩn là ai?",
  "Cái thùng bí ẩn cuối Mùa 1 cuối cùng cũng mở ra, và đây là hàng xóm mới ai cũng bất ngờ. Bạn đoán đúng chưa? Bình luận nhé!",
  ["#mua2", "#hocon"],
  "Cả nhóm nín thở vây quanh cái thùng đang rung lắc bần bật. | street | {A}:surprise, {B}:cry, {PANDA}:surprise",
  "{A} lấy hết can đảm, từ từ kéo nắp thùng lên. | street | {A}:point, {B}:cry",
  "Nắp bật tung, một chú hổ con nhảy phốc ra, bụng kêu ọc ạch! | street | {TIGER}:jump, {A}:fall, {B}:cry",
  "{TIGER} nhìn quanh, rồi hỏi nhỏ xíu: nhà ai có gì ăn không? | street | {TIGER}:talk, {PANDA}:laugh | {TIGER}: Cho mình xin chút gì ăn với...",
  "{PANDA} lập tức rủ về nhà, vì ai đói bụng cũng là bạn! | street | {PANDA}:wave, {TIGER}:jump, {A}:laugh")
E("Hổ Con ăn sạch tủ lạnh nhà Tếu trong một phút", "Tủ lạnh trống trơn sau một phút!",
  "Hổ Con ăn khỏe đến mức cái tủ lạnh trống trơn chỉ sau một phút. Nhà bạn ai ăn khỏe nhất? Tag người đó nhé!",
  ["#mua2", "#hocon"],
  "{A} mời {TIGER} vào nhà, tự hào khoe tủ lạnh đầy ắp. | indoor | {A}:wave, {TIGER}:walk",
  "{TIGER} mở tủ ra, mắt sáng rực như hai ngọn đèn. | indoor | {TIGER}:surprise, {A}:talk",
  "Một phút sau, tiếng nhai rộn ràng, đồ ăn biến mất từng đĩa. | indoor | {TIGER}:jump, {A}:surprise",
  "{A} mở tủ ra, bên trong chỉ còn một ngọn đèn nhỏ sáng trưng. | indoor | {A}:cry, {TIGER}:laugh",
  "{TIGER} gãi đầu xin lỗi và hứa sẽ đi chợ phụ {A} mai này. | indoor | {TIGER}:talk, {A}:laugh | {TIGER}: Mai mình mua đền nhé!")
E("Hổ Con gầm thử một tiếng: Mít Ướt khóc cả buổi sáng", "Một tiếng gầm làm cả phố hoảng!",
  "Hổ Con chỉ muốn chào hỏi mà tiếng gầm làm cả khu phố rung chuyển. Bạn có sợ tiếng động lớn không? Bình luận nhé!",
  ["#mua2", "#hocon"],
  "{TIGER} muốn chào {B} thật to cho thân thiện. | park | {TIGER}:wave, {B}:walk",
  "Nó hít một hơi thật sâu, rồi gầm lên một tiếng rung cả công viên! | park | {TIGER}:talk, {B}:surprise",
  "{B} hét toáng, ngã ngồi xuống đất và khóc nức nở. | park | {B}:cry, {TIGER}:surprise",
  "{TIGER} cuống quýt dỗ, nhưng càng dỗ thì {B} càng khóc to. | park | {TIGER}:talk, {B}:cry",
  "{A} bày cách gầm khẽ thôi, {TIGER} kêu meo meo, ai cũng cười. | park | {TIGER}:laugh, {B}:laugh, {A}:laugh")
E("Hổ Con sợ sấm chớp: chui đâu cũng bị lộ đuôi", "Hổ Con sợ sấm chớp, trốn đâu?",
  "Chú hổ con mạnh nhất xóm lại sợ sấm chớp, và cái đuôi thì cứ lòi ra ngoài. Bạn sợ điều gì nhất? Kể nhé!",
  ["#mua2", "#hocon"],
  "Trời đang trong xanh bỗng kéo mây đen, sấm ầm ầm vang lên. | rain | {TIGER}:surprise",
  "{TIGER} chui tọt vào gầm ghế, run như cầy sấy. | rain | {TIGER}:sit",
  "{A} đi ngang qua, thấy cái đuôi vằn vện thò ra khỏi gầm ghế. | rain | {A}:point, {TIGER}:cry",
  "Sấm lại nổ, {TIGER} nhảy phốc lên, ôm chặt lấy {A}. | rain | {TIGER}:jump, {A}:surprise",
  "{A} che ô cho cả hai và kể chuyện cười cho đến khi hết mưa. | rain | {A}:laugh, {TIGER}:laugh")
E("Hổ Con học bơi: sợ nước mà cứ muốn nhảy xuống", "Hổ sợ nước mà vẫn nhảy xuống?",
  "Hổ Con rất muốn học bơi dù đang sợ nước, và cả nhóm có cách rất bất ngờ để giúp. Bạn biết bơi chưa? Bình luận nhé!",
  ["#mua2", "#hocon", "#bienxanh"],
  "Cả nhóm rủ {TIGER} ra biển, nhưng {TIGER} đứng xa sóng cả chục bước. | beach | {TIGER}:cry, {A}:wave",
  "{PANDA} làm mẫu, nằm ngửa nổi bồng bềnh như một cái phao. | beach | {PANDA}:laugh, {TIGER}:surprise",
  "{TIGER} thử đặt một chân xuống nước, rồi rụt lại ngay. | beach | {TIGER}:jump, {B}:laugh",
  "Một con sóng nhỏ ập vào, kéo {TIGER} ngã lăn ra cát. | beach | {TIGER}:fall, {A}:laugh",
  "{TIGER} ngồi dậy, cười toe: nước mát ghê, cho mình học tiếp! | beach | {TIGER}:laugh, {PANDA}:wave | {TIGER}: Nước mát ghê, học tiếp nào!")
E("Hổ Con đi lạc giữa phố: nhà mình ở đâu nhỉ?", "Đi lạc rồi, nhà mình đâu?",
  "Mải đuổi theo một chiếc lá, Hổ Con đi lạc giữa phố và nhớ ra mình chưa thuộc đường về. Bạn từng đi lạc chưa? Kể nhé!",
  ["#mua2", "#hocon"],
  "{TIGER} mải đuổi theo một chiếc lá bay, chạy mãi ra khỏi xóm. | street | {TIGER}:run",
  "Dừng lại nhìn quanh, ngã tư nào cũng na ná nhau. | street | {TIGER}:think",
  "Trời tối dần, {TIGER} ngồi xuống vỉa hè, nước mắt lưng tròng. | street | {TIGER}:cry",
  "{B} đi ngang qua, nghe tiếng nức nở liền chạy lại hỏi han. | street | {B}:surprise, {TIGER}:cry",
  "{B} nắm tay dẫn {TIGER} về, cả xóm đã đứng chờ sẵn ở cổng. | street | {B}:wave, {TIGER}:jump, {A}:wave")
E("Cáo lén làm bánh tặng Hổ Con: bí mật bị lộ vì mùi thơm", "Cáo lén làm bánh, ai biết không?",
  "Cáo đã đổi tính, nhưng việc tốt vẫn muốn làm lén. Bạn có bao giờ làm việc tốt thầm lặng không? Bình luận nhé!",
  ["#mua2", "#caolauca"],
  "{FOX} đóng kín cửa bếp, lén làm một mẻ bánh thật to. | indoor | {FOX}:talk",
  "Mùi bánh thơm bay tận ra ngõ, kéo {TIGER} bước tới. | indoor | {TIGER}:walk, {FOX}:surprise",
  "{FOX} hốt hoảng giấu bánh ra sau lưng, mặt đỏ bừng. | indoor | {FOX}:surprise, {TIGER}:point",
  "{TIGER} cười: bạn làm bánh tặng mình đúng không? Mình ngửi thấy hết rồi! | indoor | {TIGER}:laugh, {FOX}:cry",
  "{FOX} gãi đầu đưa cả khay bánh, hai bạn chia nhau ăn vui vẻ. | indoor | {FOX}:laugh, {TIGER}:jump")
E("Thi ăn bánh bao: Gấu Trúc và Hổ Con ai thắng?", "Thi ăn bánh bao: ai thắng đây?",
  "Hai đối thủ ăn khỏe nhất xóm đối đầu, và kết quả không ai ngờ tới. Bạn đoán ai thắng? Bình luận dự đoán nhé!",
  ["#mua2", "#hocon"],
  "{PIG} bày mười hai cái bánh bao lên bàn, hô vang: bắt đầu! | indoor | {PIG}:point, {PANDA}:jump, {TIGER}:jump",
  "Cả hai ăn như gió, bánh bao biến mất từng cái một. | indoor | {PANDA}:laugh, {TIGER}:laugh",
  "Còn một cái cuối cùng, hai bạn cùng chộp, giằng co không ai chịu thua. | indoor | {PANDA}:surprise, {TIGER}:surprise",
  "Cái bánh bị xé làm đôi, mỗi người cầm một nửa. | indoor | {PANDA}:fall, {TIGER}:fall, {PIG}:laugh",
  "{PIG} tuyên bố: hòa nhau, cả hai cùng thắng! Hai bạn ôm nhau cười. | indoor | {PIG}:laugh, {PANDA}:laugh, {TIGER}:laugh")
E("Hổ Con đau bụng: Thỏ Bông thám tử đi tìm thủ phạm", "Hổ Con đau bụng, thủ phạm là ai?",
  "Thám tử Thỏ Bông điều tra vụ đau bụng bí ẩn và thủ phạm khiến ai cũng bật cười. Bạn đã bao giờ ăn no đến phát ốm chưa? Kể nhé!",
  ["#mua2", "#thamtu"],
  "{TIGER} ôm bụng rên rỉ, cả xóm lo lắng chạy tới. | indoor | {TIGER}:cry, {A}:surprise",
  "{RABBIT} đeo kính thám tử, lật từng dấu vết trong bếp. | indoor | {RABBIT}:think, {A}:point",
  "Vỏ bánh bao, vỏ chuối, hạt dưa rơi vãi khắp nơi. | indoor | {RABBIT}:point, {B}:surprise",
  "{RABBIT} đọc lại sổ tay, rồi chỉ thẳng vào {TIGER}: thủ phạm là bạn! | indoor | {RABBIT}:point, {TIGER}:surprise | {RABBIT}: Thủ phạm chính là bạn đấy!",
  "{TIGER} gục mặt hứa sẽ ăn từ từ thôi, cả nhà phá lên cười. | indoor | {TIGER}:cry, {RABBIT}:laugh, {A}:laugh")
E("Tiệc chào mừng Hổ Con: ai gõ cửa lúc nửa đêm?", "Nửa đêm ai gõ cửa nhà Hổ Con?",
  "Bữa tiệc chào mừng vui nhất xóm lại kết thúc bằng một tiếng gõ cửa bí ẩn lúc nửa đêm. Bạn đoán ai đang đứng ngoài cửa? Bình luận nhé!",
  ["#mua2", "#hocon"],
  "Cả xóm tụ họp mừng {TIGER} chính thức trở thành hàng xóm. | indoor | {PANDA}:wave, {A}:clap, {TIGER}:jump",
  "{TIGER} cảm động khóc òa, nước mắt rơi xuống cả đĩa bánh. | indoor | {TIGER}:cry, {A}:laugh",
  "{NOI} chống gậy bước vào, mỉm cười thông báo Tết sắp đến rồi! | indoor | {NOI}:wave, {A}:jump | {NOI}: Tết sắp đến rồi, các cháu ơi!",
  "Tiệc tan, cả xóm về ngủ, khu phố im lặng như tờ. | night | {A}:sit",
  "Lúc nửa đêm, có tiếng cốc cốc cốc, ai đó đang gõ cửa nhà {TIGER}! | night | {TIGER}:surprise, {A}:surprise")

# ---------------------------- Mạch 8: Tết đến rồi ----------------------------
E("Dọn nhà đón Tết: sàn nhà trơn như sân trượt băng", "Lau sàn xong, ai cũng trượt ngã!",
  "Tết đến thì phải dọn nhà thật sạch, và cái sàn bóng loáng khiến cả nhà ngã lăn. Bạn có hay dọn nhà ngày Tết không? Bình luận nhé!",
  ["#mua2", "#tet"],
  "Sáng nay cả nhà dọn dẹp đón Tết, {A} giành phần lau sàn. | indoor | {A}:walk",
  "{A} lau đi lau lại, sàn bóng đến mức soi được cả mặt. | indoor | {A}:jump",
  "{B} bước vào, trượt một đường dài như đang trượt băng. | indoor | {B}:fall, {A}:surprise",
  "{TIGER} chạy tới đỡ, nhưng cũng trượt luôn, cả hai lăn tròn. | indoor | {TIGER}:fall, {B}:cry",
  "Cuối cùng cả nhà thích quá, biến sàn nhà thành sân trượt luôn! | indoor | {A}:laugh, {B}:laugh, {TIGER}:laugh")
E("Đi chợ hoa: Gấu Trúc ôm nhầm cây quất khổng lồ", "Gấu Trúc ôm cây quất to bằng nhà!",
  "Đi chợ hoa Tết mà chọn nhầm cây quất khổng lồ, và cả nhóm chật vật đưa nó về. Nhà bạn Tết chưng hoa gì? Bình luận nhé!",
  ["#mua2", "#tet"],
  "Chợ hoa Tết đông vui, ai cũng chọn hoa mai hoa đào thật đẹp. | street | {A}:walk, {PANDA}:walk",
  "{PANDA} nhìn thấy một cây quất sai trĩu quả, thích mê. | street | {PANDA}:jump, {A}:point",
  "Cây quất to quá, {PANDA} ôm không nổi, đội lên cả đầu. | street | {PANDA}:fall, {A}:surprise",
  "Cây quất che kín mắt, {PANDA} đi một bước là đụng một gian hàng. | street | {PANDA}:walk, {B}:cry",
  "Cuối cùng cả nhóm xúm vào khiêng về, cây quất chiếm hết phòng khách. | street | {A}:laugh, {PANDA}:laugh, {B}:laugh")
E("Gói bánh chưng: cái bánh méo mó nhất xóm", "Bánh chưng gì mà méo xẹo?",
  "Lần đầu gói bánh chưng, cái bánh méo như bàn chân, nhưng lại là cái ngon nhất. Nhà bạn có gói bánh chưng không? Kể nhé!",
  ["#mua2", "#tet", "#banhchung"],
  "{PIG} dạy cả xóm gói bánh chưng, ai cũng hăng hái. | indoor | {PIG}:talk, {A}:jump",
  "{A} gói lá dong ngược xuôi, buộc dây đến rối cả tay. | indoor | {A}:sit",
  "{B} gói xong cái bánh méo xẹo, tròn một góc, vuông một góc. | indoor | {B}:laugh, {PIG}:surprise",
  "{PIG} nhìn thấy, không nhịn được cười, nhưng vẫn cho vào nồi. | indoor | {PIG}:laugh, {B}:cry",
  "Nồi vừa mở, cái bánh méo lại là cái thơm ngon nhất! | indoor | {B}:jump, {PIG}:surprise")
E("Canh nồi bánh chưng giữa đêm: ngủ gật là hỏng việc", "Canh nồi bánh chưng giữa đêm!",
  "Canh nồi bánh chưng thâu đêm tưởng dễ mà khó hơn nghĩ. Bạn có từng thức đêm canh nồi bánh chưng không? Bình luận nhé!",
  ["#mua2", "#tet", "#banhchung"],
  "Đêm khuya, {A} và {TIGER} ngồi canh nồi bánh chưng bên bếp lửa. | night | {A}:sit, {TIGER}:sit",
  "{A} hứa không ngủ, mắt mở thao láo nhìn ngọn lửa. | night | {A}:talk",
  "Chỉ vài phút sau, {A} gục xuống, ngáy khò khò. | night | {A}:sit, {TIGER}:laugh",
  "{TIGER} cũng gật gù rồi ngủ, nước trong nồi cạn dần. | night | {TIGER}:sit, {A}:sit",
  "{NOI} dậy uống nước, thấy nồi sắp cạn liền châm thêm nước, mỉm cười. | night | {NOI}:laugh, {A}:sit")
E("Lì xì năm mới: Bé Na giấu phong bao ở đâu mất rồi?", "Phong bao lì xì biến mất!",
  "Nhận lì xì xong cất kỹ quá nên tìm mãi không thấy, và nơi cất khiến cả nhà bật cười. Bạn hay cất lì xì ở đâu? Kể nhé!",
  ["#mua2", "#tet", "#lixi"],
  "{NA} nhận được ba phong bao đỏ thắm, cười tít cả mắt. | indoor | {NA}:jump, {NOI}:laugh",
  "{NA} sợ mất nên cất vào một chỗ thật kín, kín đến mức quên luôn. | indoor | {NA}:think",
  "Đến lúc muốn mua kẹo, {NA} lục tung cả nhà mà không thấy phong bao đâu. | indoor | {NA}:cry, {A}:surprise",
  "{A} giúp tìm kiếm khắp nơi, từ gầm giường đến nồi cơm. | indoor | {A}:walk, {NA}:cry",
  "Hóa ra phong bao nằm ngay trong đôi dép {NA} đang đi! | indoor | {NA}:surprise, {A}:laugh")
E("Tập múa lân: ai ở trong đầu lân thì sợ nhất", "Múa lân mà đầu lân chạy mất!",
  "Tập múa lân tưởng dễ mà đầu lân và đuôi lân cứ chạy mỗi nơi một ngả. Bạn đã xem múa lân chưa? Bình luận nhé!",
  ["#mua2", "#tet", "#mualan"],
  "Cả xóm tập múa lân, {DOG} nhận phần đầu lân, mừng rơn. | park | {DOG}:jump, {A}:clap",
  "{TIGER} ở phần đuôi lân, chân to quá nên cứ đạp lên chân {DOG}. | park | {TIGER}:walk, {DOG}:fall",
  "Con lân quay trái, quay phải, rồi cuộn tròn như cuộn len. | park | {DOG}:jump, {TIGER}:fall",
  "{A} đánh trống, nhịp trống làm con lân nhảy dựng lên. | park | {A}:clap, {DOG}:jump",
  "Cuối cùng cả hai nhảy khớp nhịp, con lân đẹp lộng lẫy, cả xóm vỗ tay. | park | {DOG}:dance, {TIGER}:dance, {B}:clap")
E("Mèo Mướp đi chúc Tết: ngủ gật ngay trong phong bao", "Mèo Mướp chúc Tết mà ngủ gật!",
  "Mèo Mướp lười đến mức đi chúc Tết cũng ngủ gật ngay giữa đường. Bạn có hay ngủ nướng ngày Tết không? Bình luận nhé!",
  ["#mua2", "#tet", "#meomuop"],
  "{CAT} mặc áo mới đi chúc Tết, vừa đi vừa ngáp dài. | street | {CAT}:walk",
  "Đến nhà đầu tiên, {CAT} chưa kịp chúc đã dụi mắt lim dim. | street | {CAT}:sit, {A}:surprise",
  "Nhà thứ hai, {CAT} nằm lăn ra thảm ngủ khò khò. | indoor | {CAT}:sit, {B}:point",
  "Nhà thứ ba, mọi người tưởng {CAT} là một cái gối bông nên đặt sách lên. | indoor | {CAT}:sit, {A}:laugh",
  "Về nhà, {CAT} mới nhớ chưa chúc ai, nhưng nhận được ba phong bao. | indoor | {CAT}:surprise, {NOI}:laugh")
E("Mâm ngũ quả bí ẩn: ai ăn mất quả xoài?", "Mâm ngũ quả mất một quả!",
  "Mâm ngũ quả vừa bày xong đã mất đi một quả, và thủ phạm để lại dấu vết rất dễ thương. Nhà bạn mâm ngũ quả có gì? Bình luận nhé!",
  ["#mua2", "#tet", "#thamtu"],
  "{NOI} bày xong mâm ngũ quả đẹp như tranh rồi đi nghỉ. | indoor | {NOI}:talk",
  "Vừa quay lại, mâm chỉ còn bốn loại quả, mất đúng quả xoài. | indoor | {NOI}:surprise, {RABBIT}:think",
  "{RABBIT} soi kính lúp, tìm thấy dấu chân nhỏ xíu trên bàn. | indoor | {RABBIT}:point, {A}:surprise",
  "Dấu chân dẫn tới sau tủ, nơi {MOUSE} đang ôm quả xoài ngủ say. | indoor | {MOUSE}:sit, {RABBIT}:point",
  "{NOI} cười: thôi cho nó quả xoài, ông cắt thêm quả khác. Cả nhà ăn cùng. | indoor | {NOI}:laugh, {MOUSE}:laugh")
E("Đêm giao thừa: Ông Nội biến mất ngay lúc pháo hoa", "Giao thừa mà Ông Nội đâu rồi?",
  "Đêm giao thừa vui nhất năm lại thiếu mất Ông Nội, và cả nhóm lần theo dấu vết đến một nơi bất ngờ. Bạn đón giao thừa cùng ai? Kể nhé!",
  ["#mua2", "#tet", "#giaothua"],
  "Đêm giao thừa, cả xóm tụ họp ngoài sân chờ pháo hoa. | night | {A}:wave, {B}:wave",
  "Còn một phút nữa, {A} chợt nhận ra không thấy {NOI} đâu cả. | night | {A}:surprise, {B}:cry",
  "Cả nhóm chia nhau đi tìm, vừa chạy vừa gọi tên ông. | night | {A}:run, {B}:run",
  "{RABBIT} thấy dấu giày dẫn tới cổng sau, nơi đèn lồng sáng lung linh. | night | {RABBIT}:point, {A}:walk",
  "Ở đó, {NOI} đang cầm một nhành mai nở đúng lúc pháo hoa nổ tung! | night | {NOI}:laugh, {A}:jump")
E("Nhành mai nở đúng giao thừa: bức thư lạ nằm dưới gốc", "Dưới gốc mai có bức thư lạ!",
  "Giao thừa vừa qua, dưới gốc mai nở hoa có một bức thư lạ gửi cho cả nhóm. Bạn đoán ai viết thư? Bình luận nhé!",
  ["#mua2", "#tet", "#giaothua"],
  "Pháo hoa tắt dần, cả xóm ngắm nhành mai nở rộ trong đêm. | night | {A}:sit, {B}:sit",
  "{NOI} bảo, cây mai này ông trồng từ lúc nhỏ, đợi đúng đêm nay mới nở. | night | {NOI}:talk, {A}:surprise",
  "{TIGER} nhặt được một phong thư cũ dưới gốc cây, chữ viết nghiêng nghiêng. | night | {TIGER}:point, {B}:surprise",
  "{A} mở thư, chỉ có một dòng: hãy tìm chiếc diều đầu tiên của ông. | night | {A}:think, {NOI}:laugh",
  "{NOI} chỉ mỉm cười không nói gì, bí mật được giữ đến cùng. | night | {NOI}:laugh, {A}:surprise")

# ---------------------------- Mạch 9: Xuân rộn ràng ----------------------------
E("Thả diều đầu xuân: diều kéo Tí Tếu bay lên trời", "Diều kéo cả người bay lên trời!",
  "Chiếc diều cũ của Ông Nội to và khỏe đến mức kéo cả người bay lên. Bạn từng thả diều chưa? Bình luận nhé!",
  ["#mua2", "#thadieu"],
  "{A} mang chiếc diều cũ của {NOI} ra công viên thả thử. | park | {A}:walk",
  "Diều gặp gió, bay vút lên cao, căng dây như dây cung. | park | {A}:jump",
  "Gió mạnh quá, {A} bị kéo chạy theo, chân sắp rời khỏi mặt đất. | park | {A}:run, {B}:surprise",
  "{B} và {TIGER} chạy tới ôm chặt lấy {A}, cả ba chạy vòng vòng. | park | {B}:run, {TIGER}:run",
  "Cuối cùng dây đứt, diều bay mất, nhưng cả nhóm cười ngặt nghẽo. | park | {A}:laugh, {B}:laugh, {TIGER}:laugh")
E("Hội chợ xuân: trò ném vòng khó nhất thế giới", "Ném vòng mãi vẫn không trúng!",
  "Trò ném vòng nhìn thì dễ mà ném mãi không trúng, cho đến khi có người nghĩ ra mẹo. Bạn chơi trò gì ở hội chợ xuân? Kể nhé!",
  ["#mua2", "#hoichoxuan"],
  "Hội chợ xuân rực rỡ đèn lồng, {A} nhắm trúng gian ném vòng. | street | {A}:point",
  "{A} ném mười chiếc vòng, chiếc nào cũng bay lệch sang một bên. | street | {A}:fall, {B}:laugh",
  "{B} thử, vòng bay thẳng lên trời rồi rơi trúng đầu {A}. | street | {B}:surprise, {A}:cry",
  "{RABBIT} tính toán rồi ném nhẹ nhàng, vòng rơi gọn vào cột. | street | {RABBIT}:jump, {A}:surprise",
  "{RABBIT} tặng giải thưởng cho {A}, cả hai chia nhau con gấu bông. | street | {RABBIT}:laugh, {A}:jump")
E("Dã ngoại ở công viên: kiến cũng muốn ăn cùng", "Đại quân kiến đến dự picnic!",
  "Picnic đang vui thì cả đội kiến kéo đến dự tiệc, và cách giải quyết khiến ai cũng phì cười. Bạn mang gì đi picnic? Bình luận nhé!",
  ["#mua2", "#picnic"],
  "Cả nhóm trải thảm picnic dưới gốc cây, bày đầy bánh trái. | park | {A}:sit, {PANDA}:sit, {B}:sit",
  "{PANDA} cắn miếng đầu tiên, rồi cắn miếng thứ hai, đĩa trống ngay. | park | {PANDA}:laugh, {B}:surprise",
  "Một hàng kiến dài bò lên thảm, mang theo từng mẩu bánh đi. | park | {B}:cry, {A}:point",
  "{TIGER} định gầm đuổi, nhưng kiến chẳng sợ mà còn leo lên đầu. | park | {TIGER}:surprise, {A}:laugh",
  "Cả nhóm chia nửa bánh cho kiến rồi ăn cùng nhau, vui như hội. | park | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Mưa xuân bất chợt: một chiếc ô, năm người chen chúc", "Một chiếc ô, năm người chen chúc!",
  "Mưa xuân bất chợt mà chỉ có đúng một chiếc ô, và cách chia ô của cả nhóm thật có một không hai. Nếu là bạn, bạn sẽ làm gì? Bình luận nhé!",
  ["#mua2", "#muaxuan"],
  "Trời đang nắng bỗng mưa xuân ập xuống, cả nhóm chạy loạn. | rain | {A}:run, {B}:run, {PANDA}:run",
  "Chỉ có {A} mang một chiếc ô nhỏ xíu, năm người chen chúc. | rain | {A}:surprise, {B}:cry",
  "{PANDA} chiếm hết một nửa ô, những người còn lại ướt sũng. | rain | {PANDA}:laugh, {B}:cry",
  "Cả nhóm đứng sát nhau, đi từng bước theo nhịp một hai. | rain | {A}:walk, {B}:walk, {PANDA}:walk",
  "Về đến nhà thì mưa tạnh, cả bọn ướt như chuột lột mà cười vang. | rain | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Lớp vẽ của Cô Giáo Hoa: bức tranh của Gấu Trúc là gì?", "Bức tranh này vẽ cái gì vậy?",
  "Bức tranh của Gấu Trúc làm cả lớp đứng hình, vì chẳng ai đoán ra đó là gì. Bạn đoán đó là gì? Bình luận nhé!",
  ["#mua2", "#hocve"],
  "{GV} ra đề: hôm nay các em hãy vẽ khu phố của mình! | indoor | {GV}:talk, {A}:jump",
  "{A} vẽ nhà cửa ngay ngắn, {B} vẽ hoa lá rực rỡ. | indoor | {A}:sit, {B}:sit",
  "{PANDA} vẽ một đống nét xoắn xuýt, màu đen màu trắng chen nhau. | indoor | {PANDA}:think, {GV}:surprise",
  "{GV} hỏi em vẽ gì thế? {PANDA} đáp: vẽ bụng đói của em! | indoor | {GV}:surprise, {PANDA}:laugh | {PANDA}: Em vẽ bụng đói của em!",
  "Cả lớp cười ngặt nghẽo, nhưng ai cũng thấy bức tranh có hồn. | indoor | {GV}:laugh, {A}:laugh, {B}:laugh")
E("Chuột Nhắt mất miếng phô mai: Thỏ Bông thám tử vào cuộc", "Miếng phô mai biến mất!",
  "Miếng phô mai quý nhất của Chuột Nhắt biến mất, và thủ phạm là một người ai cũng quen. Bạn đoán ai? Bình luận nhé!",
  ["#mua2", "#thamtu"],
  "{MOUSE} khóc òa vì miếng phô mai để dành đã biến mất. | indoor | {MOUSE}:cry, {RABBIT}:surprise",
  "{RABBIT} đeo kính, soi từng góc nhà, tìm dấu vết. | indoor | {RABBIT}:think",
  "Trên sàn có vài vụn phô mai, dẫn ra sau cánh cửa. | indoor | {RABBIT}:point, {MOUSE}:surprise",
  "Ở đó, {CAT} đang nằm ngủ, bụng căng tròn, miệng còn dính vụn. | indoor | {CAT}:sit, {RABBIT}:point",
  "{CAT} xin lỗi, hứa đền phô mai, và {MOUSE} tha thứ ngay. | indoor | {CAT}:cry, {MOUSE}:laugh")
E("Thi chạy mùa xuân: Bé Na bất ngờ về nhất", "Bé Na bất ngờ về nhất!",
  "Cả xóm thi chạy mùa xuân, và người về nhất lại là người nhỏ nhất, nhờ một mẹo nhỏ. Bạn có hay chạy buổi sáng không? Bình luận nhé!",
  ["#mua2", "#thichay"],
  "Sáng mùa xuân, cả xóm xếp hàng trên đường chạy dài. | park | {A}:run, {DOG}:run, {TIGER}:run",
  "Súng hiệu nổ, {DOG} và {TIGER} lao vút đi như tên bắn. | park | {DOG}:run, {TIGER}:run",
  "{NA} chạy chậm hơn, nhưng cứ đều đều từng bước một. | park | {NA}:walk",
  "Hai bạn kia chạy quá nhanh, tông vào nhau ngã chổng vó ngay vạch đích. | park | {DOG}:fall, {TIGER}:fall",
  "{NA} nhẹ nhàng bước qua vạch, cả xóm reo lên, {NA} thắng! | park | {NA}:jump, {A}:clap")
E("Cả xóm dọn công viên: rác biết đi chơi trốn tìm", "Cả xóm dọn công viên cuối tuần!",
  "Cả khu phố cùng dọn công viên và tìm ra một thứ không ai ngờ nằm dưới đống lá. Bạn có tham gia dọn dẹp bao giờ chưa? Bình luận nhé!",
  ["#mua2", "#dondep"],
  "Sáng cuối tuần, cả xóm cầm chổi, cầm xẻng đến dọn công viên. | park | {A}:wave, {BV}:wave",
  "{BV} chia khu vực, ai cũng vừa làm vừa hát vang. | park | {BV}:point, {A}:dance",
  "{PANDA} nhặt rác chậm chạp vì cứ dừng lại ăn trái cây rơi. | park | {PANDA}:sit, {A}:laugh",
  "{DOG} đào bới đống lá và sủa lên: dưới này có hộp gì đó! | park | {DOG}:jump, {A}:surprise",
  "Cả nhóm vây quanh chiếc hộp gỗ nhỏ, bên trên khắc tên Ông Nội. | park | {A}:surprise, {DOG}:surprise")
E("Hộp gỗ của Ông Nội: bên trong chiếc diều đầu tiên", "Hộp gỗ cũ giấu chiếc diều đầu tiên!",
  "Bí mật mà Ông Nội giấu bao năm cuối cùng cũng được mở ra, ai cũng xúc động. Bạn có món đồ cũ nào đáng nhớ không? Kể nhé!",
  ["#mua2", "#ongnoi"],
  "{NOI} nhìn chiếc hộp gỗ, đôi mắt ông long lanh xúc động. | park | {NOI}:surprise, {A}:wave",
  "{A} đặt hộp vào tay ông: ông mở ra đi ạ! | park | {A}:talk, {NOI}:think | {A}: Ông mở ra đi ạ!",
  "Bên trong là chiếc diều đầu tiên ông làm từ ngày còn bé. | park | {NOI}:laugh, {B}:surprise",
  "Ông kể chuyện hồi nhỏ, cả nhóm ngồi quanh nghe say mê. | park | {NOI}:talk, {A}:sit, {B}:sit",
  "Ông đưa diều cho {A}: cháu giữ nhé, nhớ thả cho bay thật cao. | park | {NOI}:wave, {A}:jump")
E("Bưu kiện lạ gửi cho Tí Tếu: người gửi là ai?", "Bưu kiện lạ gửi đến cho Tí Tếu!",
  "Mùa 2 khép lại bằng một bưu kiện kỳ lạ gửi đến nhà Tí Tếu, và người gửi khiến ai cũng bất ngờ. Bạn đoán trong đó có gì? Bình luận nhé!",
  ["#mua2", "#mua3"],
  "Một chú bưu tá gõ cửa nhà {A}, tay ôm một bưu kiện kỳ lạ. | street | {A}:surprise",
  "Bưu kiện nặng trịch, không có tên người gửi, chỉ có một dấu vẽ tay. | street | {A}:think, {B}:point",
  "Cả nhóm xúm lại, {RABBIT} soi kính lúp: nét chữ này quen quen! | street | {RABBIT}:think, {A}:surprise",
  "Gói quà bỗng kêu tích tắc, rung lên bần bật. | street | {A}:fall, {B}:cry",
  "{A} run run mở nắp: bên trong có một tấm bản đồ. Hẹn Mùa 3! | street | {A}:wave, {RABBIT}:wave")


# ============================== MÙA 3, 4, 5 (mỗi mùa một file seasonN.py) ==============================
# Mỗi file có NAME (tên mùa), ARCS = [(số tập trong mùa bắt đầu từ 1, tên mạch), ...] và build(E) gọi E(...) như trên.
# Chạy lần lượt theo thứ tự mùa, số tập nối tiếp từ tập 91. File chưa có thì bỏ qua.
def _load_seasons():
    import importlib
    for sn in (3, 4, 5):
        try:
            mod = importlib.import_module(f"season{sn}")
        except ModuleNotFoundError as e:
            if e.name != f"season{sn}":
                raise
            continue
        start = len(EPISODES) + 1
        _CUR.update(season=sn, start=start)
        SEASONS.append((start, mod.NAME))
        ARCS.extend((start + a - 1, name) for a, name in mod.ARCS)
        mod.build(E)


_load_seasons()
