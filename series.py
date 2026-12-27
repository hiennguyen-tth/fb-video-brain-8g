"""Bộ truyện dài tập "Que Tếu – Mùa 1: Khu phố vui nhộn" (60 tập, đăng theo thứ tự).

6 mạch truyện, mỗi mạch 10 tập: Hàng xóm mới · Trường học vui nhộn · Bếp nhà Tếu · Biệt đội thú cưng · Mùa đông đến ·
Chờ Noel và cuối năm. Nhân vật cố định (gags.CAST): Tí Tếu (xanh, hậu đậu), Mít Ướt (đỏ, hay khóc nhè),
Gấu Trúc Bông (tham ăn, hiền), Mèo Mướp (lười), Cún Vàng (hiếu động), Thỏ Bông (thông minh).
Mỗi dòng giống thư viện gags.py:  lời kể | nền | Tên:hành động | Tên: thoại  (ô giữ chỗ {A} {B} {PANDA} {CAT} {DOG} {RABBIT})."""
SEASON = "Mùa 1: Khu phố vui nhộn"
ARCS = [(1, "Hàng xóm mới"), (11, "Trường học vui nhộn"), (21, "Bếp nhà Tếu"), (31, "Biệt đội thú cưng"),
        (41, "Mùa đông đến"), (51, "Chờ Noel và cuối năm")]
EPISODES = []


def E(title, hook, caption, tags, *lines):
    n = len(EPISODES) + 1
    EPISODES.append({"id": f"s1e{n:02d}", "episode": n, "title": title, "hook": hook, "caption": caption,
                     "tags": list(tags), "lines": list(lines)})


def arc_of(n):
    return [name for start, name in ARCS if start <= n][-1]


# ============================== Mạch 1: Hàng xóm mới ==============================
E("Hàng xóm mới chuyển đến", "Ai vừa chuyển đến khu phố?",
  "Khu phố của Tí Tếu vừa có hàng xóm mới siêu đáng yêu. Bạn đoán xem chuyện gì sẽ xảy ra tiếp theo? Bình luận nhé!", ["#gautruc"],
  "Sáng nay có một chiếc xe tải dừng trước nhà {A}, hình như có người chuyển đến. | street | {A}:surprise",
  "Từ trong xe bước ra là một bé gấu trúc tròn xoe đáng yêu. | street | {A}:think, {PANDA}:wave",
  "{A} chạy tới chào hỏi và giúp {PANDA} khiêng một chiếc thùng thật to. | street | {A}:run, {PANDA}:talk | {PANDA}: Cảm ơn bạn!",
  "Chiếc thùng nặng quá, {A} loạng choạng rồi ngã nhào xuống đất. | street | {A}:fall, {PANDA}:surprise",
  "Mở thùng ra mới biết bên trong toàn là gối bông, {A} ngượng chín cả mặt. | street | {A}:cry, {PANDA}:laugh")
E("Bữa tiệc làm quen", "Tiệc gì mà toàn là trúc?",
  "Bữa tiệc làm quen có một không hai với thực đơn toàn trúc. Bạn có dám ăn thử trúc không? Bình luận nhé!", ["#gautruc"],
  "{PANDA} mời {A} và {B} sang nhà ăn tiệc làm quen. | indoor | {PANDA}:wave, {A}:walk, {B}:walk",
  "Trên bàn chỉ có một giỏ táo và mười bó trúc xanh. | indoor | {A}:surprise, {B}:surprise, {PANDA}:talk",
  "{B} cắn thử một miếng trúc và nhăn mặt vì cứng quá. | indoor | {B}:cry, {PANDA}:laugh",
  "{A} lấy quả táo to nhất nhưng {PANDA} nhìn theo đầy tiếc nuối. | indoor | {A}:jump, {PANDA}:think",
  "Cuối cùng {A} chia đôi quả táo, cả ba cười vui vẻ suốt buổi tối. | indoor | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Tiếng động lúc nửa đêm", "Tiếng gì kêu giữa đêm vậy?",
  "Hàng xóm mới ngáy to đến mức cả khu phố phải thức giấc. Nhà bạn có ai ngáy to như vậy không? Tag người đó nhé!", ["#haihuoc"],
  "Nửa đêm, {A} bị đánh thức bởi một tiếng động rất to. | night | {A}:surprise",
  "Tiếng động ầm ầm vang lên đều đều từ nhà bên cạnh. | night | {A}:think",
  "{A} rón rén đi sang xem thử và gọi thêm {B} đi cùng. | night | {A}:walk, {B}:walk",
  "Hai bạn nhìn qua cửa sổ và thấy {PANDA} đang ngáy say sưa. | night | {A}:point, {B}:laugh, {PANDA}:sit",
  "{A} và {B} bịt tai đi về, thầm nghĩ mai phải tặng bạn một chiếc gối chống ngáy. | night | {A}:walk, {B}:cry")
E("Món quà làm quen", "Hộp quà này có gì bên trong?",
  "Món quà làm quen 'có tâm' nhất khu phố. Bạn có muốn nhận một món quà như vậy không? Bình luận nhé!", ["#gautruc"],
  "{A} chuẩn bị một hộp quà thật đẹp để tặng người bạn mới. | street | {A}:talk",
  "{A} mang hộp quà sang nhà {PANDA} và gõ cửa thật lịch sự. | street | {A}:walk, {PANDA}:wave",
  "{PANDA} háo hức mở hộp quà ra ngay trước cửa. | street | {PANDA}:jump, {A}:clap",
  "Bên trong là một chiếc đồng hồ báo thức to tướng. | street | {PANDA}:surprise, {A}:laugh",
  "{A} cười tinh nghịch: từ nay bạn sẽ không ngủ quên nữa nhé! | street | {A}:laugh, {PANDA}:cry | {A}: Dậy sớm nha!")
E("Báo thức reo inh ỏi", "Báo thức reo mà vẫn ngủ?",
  "Đặt báo thức rồi mà vẫn không dậy nổi. Bạn là team dậy sớm hay team ngủ nướng? Bình luận nhé!", ["#vuive"],
  "Sáng sớm, chiếc đồng hồ báo thức reo inh ỏi trong phòng {PANDA}. | indoor | {PANDA}:sit",
  "{PANDA} lăn qua lăn lại rồi kéo chăn trùm kín đầu ngủ tiếp. | indoor | {PANDA}:sit",
  "{A} chạy sang gõ cửa và gọi to: dậy đi tập thể dục nào! | indoor | {A}:run, {PANDA}:sit | {A}: Dậy thôi!",
  "{PANDA} bật dậy chạy ra cửa nhưng vấp chân ngã lăn quay. | indoor | {PANDA}:fall, {A}:surprise",
  "Hai bạn ngồi bệt dưới sàn cười ngặt nghẽo, quên luôn chuyện tập thể dục. | indoor | {A}:laugh, {PANDA}:laugh")
E("Đêm mất điện", "Mất điện rồi, sợ quá!",
  "Mất điện mà có bạn bè bên cạnh thì chẳng còn gì đáng sợ. Bạn có sợ bóng tối không? Bình luận nhé!", ["#vuive"],
  "Tối nay khu phố bỗng mất điện, nhà nào cũng tối om. | night | {B}:surprise",
  "{B} sợ bóng tối nên bám chặt lấy tay {A} không chịu buông. | night | {B}:cry, {A}:idle",
  "{A} nghĩ ra cách kể chuyện cười để bạn bớt sợ. | night | {A}:think, {B}:cry",
  "{PANDA} cũng sang góp vui bằng điệu nhảy vụng về nhất thế giới. | night | {PANDA}:dance, {B}:laugh",
  "Đến khi có điện lại, {B} cười to đến mức quên mất mình từng sợ. | night | {B}:laugh, {A}:laugh, {PANDA}:dance")
E("Lần đầu đi chợ", "Một đồng xu mua được gì?",
  "Một đồng xu, một mớ rau và một viên kẹo thưởng. Hồi nhỏ bạn có hay được mẹ nhờ đi chợ không? Kể mình nghe nhé!", ["#gautruc"],
  "{PANDA} lần đầu đi chợ một mình, trong túi có đúng một đồng xu. | street | {PANDA}:walk",
  "{PANDA} đứng trước hàng kẹo, mắt sáng rỡ không muốn rời. | street | {PANDA}:surprise",
  "Nhưng mẹ đã dặn phải mua rau về nấu canh cho cả nhà. | street | {PANDA}:think",
  "{PANDA} suy nghĩ thật lâu rồi quyết định mua một mớ rau tươi. | street | {PANDA}:point",
  "Bà bán hàng thấy bé ngoan quá liền tặng thêm một viên kẹo. | street | {PANDA}:jump")
E("Trốn tìm trong công viên", "Trốn kiểu này ai mà không thấy?",
  "Trốn tìm mà cái bụng không chịu trốn cùng. Bạn chơi trốn tìm có giỏi không? Tag người hay chơi cùng bạn nhé!", ["#haihuoc"],
  "{A}, {B} và {PANDA} rủ nhau chơi trốn tìm trong công viên. | park | {A}:talk, {B}:talk, {PANDA}:jump",
  "{B} nhắm mắt đếm đến mười, hai bạn kia chạy đi tìm chỗ trốn. | park | {B}:idle, {A}:run, {PANDA}:run",
  "{A} trốn sau gốc cây to, kín đến mức không ai nhìn thấy. | park | {A}:sit, {B}:think",
  "{PANDA} trốn sau một cái cây nhỏ xíu, cái bụng tròn lòi hẳn ra ngoài. | park | {PANDA}:idle, {B}:point",
  "{B} tìm ra {PANDA} ngay lập tức, cả ba cười lăn cười bò. | park | {B}:laugh, {PANDA}:laugh, {A}:laugh")
E("Tấm ảnh kỷ niệm", "Chụp mãi không được tấm nào đẹp!",
  "Ảnh chụp chung lúc nào cũng có người nhắm mắt hoặc làm mặt lạ. Nhóm bạn của bạn có ai như vậy không? Tag vào nhé!", ["#vuive"],
  "{A} rủ mọi người chụp chung một tấm ảnh kỷ niệm. | park | {A}:talk, {B}:clap",
  "{A} cài hẹn giờ trên điện thoại rồi chạy vội vào chỗ đứng. | park | {A}:run, {B}:wave",
  "Đúng lúc máy chụp, {A} vấp ngã ngay giữa khung hình. | park | {A}:fall, {B}:surprise",
  "Chụp lại lần hai thì {PANDA} lại nhắm tịt mắt vì buồn ngủ. | park | {PANDA}:sit, {B}:cry",
  "Tấm ảnh đẹp nhất hóa ra là tấm ai cũng đang cười phá lên. | park | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Người bạn thân", "Bạn thân là để làm gì?",
  "Có bạn bè thân bên cạnh thì ốm cũng mau khỏi. Bạn muốn cảm ơn người bạn nào? Tag người đó nhé!", ["#vuive"],
  "{PANDA} bị ốm, nằm trên giường không đi chơi được. | indoor | {PANDA}:sit",
  "{A} và {B} mang sang một giỏ táo và một ly trà sữa. | indoor | {A}:walk, {B}:walk, {PANDA}:sit",
  "{B} kể chuyện cười, còn {A} nhảy múa để bạn vui. | indoor | {A}:dance, {B}:talk, {PANDA}:sit",
  "{PANDA} cười đến mức quên cả mệt, ngồi bật dậy vỗ tay. | indoor | {PANDA}:clap, {A}:dance",
  "Hóa ra có bạn bè bên cạnh chính là liều thuốc tốt nhất. | indoor | {A}:laugh, {B}:laugh, {PANDA}:laugh")

# ============================== Mạch 2: Trường học vui nhộn ==============================
E("Ngày đầu đi học", "Gấu trúc đi học ngày đầu!",
  "Ngày đầu đi học ai cũng run, may mà có bạn thân giải cứu. Ngày đầu đi học của bạn thế nào? Kể mình nghe nhé!", ["#gautruc"],
  "Hôm nay {PANDA} chính thức vào học chung lớp với {A}. | indoor | {PANDA}:wave, {A}:clap",
  "Cô giáo bảo {PANDA} giới thiệu bản thân trước cả lớp. | indoor | {PANDA}:surprise, {A}:idle",
  "{PANDA} run quá, nói lắp bắp mãi không thành câu. | indoor | {PANDA}:cry, {A}:think",
  "{A} giơ tay nói to: bạn ấy ăn trúc giỏi nhất thế giới! | indoor | {A}:point, {PANDA}:surprise | {A}: Giỏi nhất!",
  "Cả lớp vỗ tay rần rần, {PANDA} cười tít mắt vì vui. | indoor | {PANDA}:laugh, {A}:clap")
E("Quên làm bài tập", "Quên bài tập thì làm sao?",
  "Quên bài tập mà có bạn tốt giảng bài giúp thì còn gì bằng. Bạn có người bạn học nào như vậy không? Tag vào nhé!", ["#vuive"],
  "Sáng nay {A} chợt nhớ ra mình chưa làm bài tập về nhà. | indoor | {A}:surprise",
  "{A} cuống cuồng định mượn vở của {B} để chép thật nhanh. | indoor | {A}:run, {B}:think",
  "{B} nói: chép thì không hiểu, để tớ giảng cho cậu. | indoor | {B}:talk, {A}:sit | {B}: Tớ chỉ cho!",
  "Hai bạn ngồi cùng nhau giải từng bài một thật chăm chú. | indoor | {A}:think, {B}:point",
  "Cô giáo khen {A} làm đúng hết, {A} nháy mắt cảm ơn {B}. | indoor | {A}:laugh, {B}:laugh")
E("Giờ ra chơi", "Quả bóng bay đi đâu rồi?",
  "Giờ ra chơi lúc nào cũng có chuyện để kể. Hồi đi học bạn hay chơi trò gì nhất? Bình luận nhé!", ["#haihuoc"],
  "Chuông reo ra chơi, {A} và {PANDA} lao ra sân thật nhanh. | park | {A}:run, {PANDA}:run",
  "Hai bạn tranh nhau quả bóng duy nhất của cả lớp. | park | {A}:jump, {PANDA}:jump",
  "{PANDA} đá mạnh quá, quả bóng bay thẳng lên ngọn cây. | park | {PANDA}:jump, {A}:surprise",
  "{A} trèo lên lấy bóng nhưng lại bị kẹt trên cành cây. | park | {A}:cry, {PANDA}:surprise",
  "Cả lớp phải đứng chồng lên nhau làm thang mới cứu được {A} xuống. | park | {A}:laugh, {PANDA}:laugh")
E("Ôn bài bằng điệu nhảy", "Vừa nhảy vừa học được không?",
  "Học bảng cửu chương bằng điệu nhảy, nhớ mãi không quên. Bạn có mẹo học bài nào hay không? Chia sẻ nhé!", ["#vuive"],
  "{B} lo lắng cả đêm vì sáng mai có bài kiểm tra toán. | indoor | {B}:cry",
  "{A} rủ {B} ôn bài bằng cách vừa nhảy vừa đọc bảng cửu chương. | indoor | {A}:dance, {B}:surprise",
  "Hai bạn nhảy suốt buổi tối, thuộc làu không sót phép tính nào. | indoor | {A}:dance, {B}:dance",
  "Vào phòng thi, {B} vừa làm bài vừa nhún nhảy theo nhịp. | indoor | {B}:dance, {A}:laugh",
  "Kết quả {B} được điểm mười, cả lớp cũng xin học điệu nhảy ấy. | indoor | {B}:jump, {A}:clap")
E("Ngủ gật trong lớp", "Ngủ gật bị cô gọi tên!",
  "Trưa nóng ngồi học mà mắt cứ díp lại. Bạn từng ngủ gật trong lớp chưa? Thú thật đi nhé!", ["#haihuoc"],
  "Trưa nay trời nóng, {PANDA} ngồi trong lớp mà mắt cứ díp lại. | indoor | {PANDA}:sit, {A}:think",
  "{PANDA} gục đầu xuống bàn ngủ ngon lành, còn ngáy khe khẽ. | indoor | {PANDA}:sit, {A}:surprise",
  "Cô giáo gọi tên, {A} vội huých tay bạn cho tỉnh. | indoor | {A}:point, {PANDA}:sit",
  "{PANDA} bật dậy trả lời: dạ, con muốn ăn trúc ạ! | indoor | {PANDA}:surprise, {A}:idle | {PANDA}: Ăn trúc ạ!",
  "Cả lớp cười ồ lên, cô giáo cũng không nhịn được cười. | indoor | {A}:laugh, {PANDA}:cry")
E("Cuộc thi chạy", "Dẫn đầu rồi mà vẫn thua?",
  "Về đích cuối cùng nhưng có bạn chạy cùng thì vẫn vui. Bạn từng thi chạy ở trường chưa? Kể mình nghe nhé!", ["#thachthuc"],
  "Trường tổ chức thi chạy, {A} quyết tâm giành giải nhất. | park | {A}:point",
  "Tiếng còi vang lên, {A} lao đi nhanh hơn tất cả mọi người. | park | {A}:run",
  "Đang dẫn đầu, {A} quay lại vẫy tay khoe với các bạn. | park | {A}:wave",
  "Chưa kịp quay lên, {A} vấp phải hòn đá và ngã sóng soài. | park | {A}:fall",
  "{B} chạy tới đỡ bạn dậy, hai bạn về đích cuối cùng mà vẫn cười tươi. | park | {B}:run, {A}:laugh")
E("Bạn mới chuyển trường", "Bí quyết học giỏi của thỏ?",
  "Bí quyết học giỏi của Thỏ Bông khiến cả lớp làm theo. Bạn có bí quyết học bài nào không? Bình luận nhé!", ["#thocon"],
  "Lớp học hôm nay có thêm một bạn mới là {RABBIT} rất thông minh. | indoor | {RABBIT}:wave, {A}:surprise",
  "{RABBIT} giải bài toán khó nhất chỉ trong một nốt nhạc. | indoor | {RABBIT}:point, {A}:surprise",
  "{A} lén nhìn sang bài của {RABBIT} để học hỏi bí quyết. | indoor | {A}:think, {RABBIT}:idle",
  "Hóa ra {RABBIT} vẽ cà rốt bên cạnh mỗi bài toán cho dễ nhớ. | indoor | {RABBIT}:laugh, {A}:surprise",
  "Từ đó cả lớp ai cũng vẽ cà rốt vào vở, cô giáo đến khổ. | indoor | {A}:laugh, {RABBIT}:laugh")
E("Tiết mục văn nghệ", "Múa sai mà vẫn được giải?",
  "Một lần múa sai biến thành tiết mục sáng tạo nhất. Bạn từng diễn văn nghệ ở trường chưa? Kể mình nghe nhé!", ["#nhaydance"],
  "Lớp chuẩn bị văn nghệ, {A}, {B} và {PANDA} được chọn để múa. | indoor | {A}:jump, {B}:clap, {PANDA}:surprise",
  "Ba bạn tập đi tập lại suốt cả tuần mà vẫn lệch nhịp. | indoor | {A}:dance, {B}:dance, {PANDA}:dance",
  "Lên sân khấu, {PANDA} hồi hộp quá nên xoay ngược hướng với mọi người. | indoor | {PANDA}:dance, {A}:surprise, {B}:surprise",
  "{A} và {B} nhanh trí xoay theo {PANDA}, biến lỗi sai thành điệu múa mới. | indoor | {A}:dance, {B}:dance, {PANDA}:dance",
  "Khán giả vỗ tay không ngớt, ba bạn nhận giải tiết mục sáng tạo nhất. | indoor | {A}:laugh, {B}:laugh, {PANDA}:jump")
E("Hộp cơm trưa bí ẩn", "Mở hộp cơm ra thấy gì?",
  "Mở hộp cơm ra chỉ thấy một tờ giấy nhắn của mẹ. May mà có bạn bè chia cơm. Bạn có hay ăn trưa cùng bạn không? Bình luận nhé!", ["#vuive"],
  "Giờ ăn trưa, {A} mở hộp cơm mẹ chuẩn bị, háo hức vô cùng. | indoor | {A}:jump",
  "Nhưng bên trong hộp chỉ có một tờ giấy nhỏ. | indoor | {A}:surprise",
  "Tờ giấy viết: mẹ vội quá chưa kịp bỏ cơm vào, con chịu khó nhé! | indoor | {A}:cry",
  "{B} và {PANDA} liền chia phần cơm của mình cho {A}. | indoor | {B}:talk, {PANDA}:wave, {A}:surprise",
  "Bữa trưa hôm đó ba bạn ăn chung, vui hơn mọi ngày. | indoor | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Giấy khen cuối tuần", "Ai được giấy khen tuần này?",
  "Không giỏi nhất lớp nhưng là người tốt bụng nhất lớp. Bạn nghĩ điều nào đáng quý hơn? Bình luận nhé!", ["#baihoc"],
  "Cuối tuần, cô giáo phát giấy khen cho những bạn chăm ngoan. | indoor | {A}:think, {B}:clap",
  "{A} hồi hộp chờ mãi mà chưa nghe gọi tên mình. | indoor | {A}:think, {B}:idle",
  "{B} và {RABBIT} đều được giấy khen, còn {A} thì vẫn chưa. | indoor | {B}:jump, {RABBIT}:clap, {A}:cry",
  "Bỗng cô giáo gọi {A} lên nhận giấy khen bạn tốt bụng nhất lớp. | indoor | {A}:surprise, {B}:clap",
  "{A} cầm tờ giấy khen mà cười tít mắt suốt đường về nhà. | indoor | {A}:laugh, {B}:laugh")

# ============================== Mạch 3: Bếp nhà Tếu ==============================
E("Tô mì cháy khét", "Lần đầu tự nấu mì!",
  "Lần đầu tự nấu mì và cái kết cháy đen thui. Bạn từng nấu hỏng món gì chưa? Kể mình nghe nhé!", ["#haihuoc"],
  "Bố mẹ đi vắng, {A} quyết định tự nấu một tô mì thật ngon. | indoor | {A}:talk",
  "{A} cho mì vào nồi rồi bỏ đi chơi game, quên cả thời gian. | indoor | {A}:jump",
  "Mùi khét bay khắp nhà, {A} hốt hoảng chạy vào bếp. | indoor | {A}:run",
  "Nồi mì cháy đen thui, cứng ngắc không ăn nổi. | indoor | {A}:cry",
  "{PANDA} sang chơi, nếm thử rồi khen giòn quá, đòi nấu thêm nồi nữa! | indoor | {PANDA}:laugh, {A}:surprise | {PANDA}: Ngon quá!")
E("Thử thách ăn chanh", "Ăn chanh không nhăn mặt nổi không?",
  "Thử thách ăn chanh không nhăn mặt, nghe dễ mà khó vô cùng. Bạn dám thử không? Tag người bạn muốn thách nhé!", ["#thachthuc"],
  "{B} thách {A} ăn hết một trái chanh mà không nhăn mặt. | indoor | {B}:point, {A}:think | {B}: Dám không?",
  "{A} tự tin cắn một miếng thật to, cố giữ vẻ mặt bình thản. | indoor | {A}:idle, {B}:surprise",
  "Mặt {A} méo xệch, mắt nhắm tịt mà miệng vẫn cố cười. | indoor | {A}:cry, {B}:laugh",
  "{B} cười chảy nước mắt rồi đòi thử để chứng minh mình giỏi hơn. | indoor | {B}:talk, {A}:point",
  "Kết quả {B} vừa liếm một cái đã nhảy dựng lên vì chua. | indoor | {B}:jump, {A}:laugh")
E("Chiếc bánh sinh nhật méo", "Bánh sinh nhật méo xệch!",
  "Chiếc bánh méo xệch nhưng là chiếc bánh đẹp nhất vì làm bằng cả tấm lòng. Bạn từng tự làm bánh tặng ai chưa? Kể nhé!", ["#vuive"],
  "Mai là sinh nhật {B}, {A} và {PANDA} bí mật làm bánh tặng bạn. | indoor | {A}:talk, {PANDA}:jump",
  "Hai bạn đập trứng mà trứng văng tung tóe khắp bếp. | indoor | {A}:surprise, {PANDA}:laugh",
  "{PANDA} lỡ tay đổ cả túi bột lên đầu {A}. | indoor | {PANDA}:surprise, {A}:cry",
  "Chiếc bánh ra lò méo xệch nhưng thơm phức. | indoor | {A}:think, {PANDA}:clap",
  "{B} nhận bánh mà cảm động đến khóc, bảo đây là chiếc bánh đẹp nhất. | indoor | {B}:cry, {A}:laugh, {PANDA}:laugh")
E("Gấu trúc ăn kiêng", "Ăn kiêng được bao lâu?",
  "Kế hoạch ăn kiêng kéo dài đúng nửa ngày. Bạn từng ăn kiêng mà bỏ cuộc chưa? Thú thật đi nhé!", ["#gautruc"],
  "{PANDA} quyết định ăn kiêng, cả ngày chỉ ăn một quả táo. | indoor | {PANDA}:point",
  "Đến trưa, bụng {PANDA} kêu ọt ọt to hơn cả tiếng nhạc. | indoor | {PANDA}:cry",
  "{A} mang sang một tô phở nóng hổi để thử lòng bạn. | indoor | {A}:walk, {PANDA}:surprise",
  "{PANDA} quay mặt đi nhưng mũi thì cứ hít lấy hít để. | indoor | {PANDA}:think, {A}:laugh",
  "Năm giây sau tô phở sạch bong, kế hoạch ăn kiêng chính thức kết thúc. | indoor | {PANDA}:laugh, {A}:laugh")
E("Ly trà sữa cuối cùng", "Chỉ còn một ly trà sữa!",
  "Nhường qua nhường lại và cái kết không ai ngờ. Bạn có hay nhường đồ ăn cho bạn thân không? Tag người đó nhé!", ["#vuive"],
  "Quán chỉ còn đúng một ly trà sữa cuối cùng. | street | {A}:surprise, {B}:surprise",
  "{A} và {B} cùng chạy đến quầy một lúc. | street | {A}:run, {B}:run",
  "Hai bạn nhường qua nhường lại mãi mà không ai chịu cầm. | street | {A}:talk, {B}:talk",
  "Trong lúc đó, {PANDA} đi ngang qua mua mất ly trà sữa. | street | {PANDA}:walk, {A}:surprise, {B}:surprise",
  "{A} và {B} nhìn nhau rồi phá lên cười, hẹn mai đến sớm hơn. | street | {A}:laugh, {B}:laugh")
E("Kẻ trộm bánh quy", "Ai ăn vụng bánh quy?",
  "Vừa quay lưng là mẻ bánh đã có chủ mới. Nhà bạn có thú cưng nào hay ăn vụng không? Bình luận nhé!", ["#chocon"],
  "{DOG} ngồi chờ ngoài bếp, mũi khịt khịt ngửi mùi thơm. | indoor | {DOG}:sit",
  "{A} đang nướng một mẻ bánh quy thơm phức. | indoor | {A}:talk, {DOG}:sit",
  "{A} vừa quay lưng, {DOG} đã ngoạm một chiếc bánh chạy biến. | indoor | {DOG}:run, {A}:surprise",
  "{A} đuổi theo {DOG} khắp nhà, ghế bàn đổ nghiêng ngả. | indoor | {A}:run, {DOG}:run",
  "Cuối cùng {A} đành làm thêm một mẻ bánh riêng cho {DOG}. | indoor | {A}:laugh, {DOG}:jump")
E("Đi siêu thị", "Giỏ hàng toàn là kẹo?",
  "Đi siêu thị với bạn thân, người lấy kẹo, người bỏ rau. Bạn thuộc kiểu nào? Bình luận nhé!", ["#vuive"],
  "{A} và {B} đi siêu thị mua đồ cho bữa tối. | street | {A}:walk, {B}:walk",
  "{A} cứ thấy kẹo là bỏ ngay vào giỏ, không cần suy nghĩ. | street | {A}:jump, {B}:surprise",
  "{B} lặng lẽ lấy hết kẹo ra và bỏ rau vào thay. | street | {B}:point, {A}:idle",
  "Ra quầy tính tiền, giỏ đồ toàn là rau, không còn viên kẹo nào. | street | {A}:cry, {B}:laugh",
  "Về đến nhà, {B} lấy ra một túi kẹo giấu sẵn làm quà cho bạn. | street | {B}:laugh, {A}:jump")
E("Món canh bí truyền", "Canh gì mà bỏ cả kẹo vào?",
  "Món canh bí truyền nhìn thì sợ mà ăn thì mê. Bạn có dám ăn thử không? Bình luận nhé!", ["#gautruc"],
  "{PANDA} tuyên bố sẽ nấu món canh bí truyền của gia đình. | indoor | {PANDA}:talk",
  "{PANDA} cho vào nồi đủ thứ: táo, cà rốt, trứng và cả kẹo. | indoor | {PANDA}:jump",
  "{A} và {B} nhìn nồi canh với ánh mắt đầy lo lắng. | indoor | {A}:think, {B}:cry, {PANDA}:laugh",
  "Hai bạn nhắm mắt nếm thử một thìa thật nhỏ. | indoor | {A}:surprise, {B}:surprise",
  "Bất ngờ món canh ngon tuyệt, cả hai xin thêm bát thứ hai. | indoor | {A}:laugh, {B}:laugh, {PANDA}:clap")
E("Quả trứng bay", "Bữa sáng bay mất tiêu!",
  "Dậy muộn, vội vàng và mất luôn bữa sáng. Bạn có hay ăn sáng vội như vậy không? Bình luận nhé!", ["#chocon"],
  "Dậy muộn, {A} vừa chạy ra đường vừa cầm một quả trứng luộc. | street | {A}:run",
  "{A} vấp phải hòn đá, quả trứng bay vút lên trời. | street | {A}:fall",
  "{DOG} nhảy lên đớp gọn quả trứng giữa không trung. | street | {DOG}:jump, {A}:surprise",
  "{A} ôm bụng đói, còn {DOG} vẫy đuôi cảm ơn rối rít. | street | {A}:cry, {DOG}:laugh",
  "Từ hôm đó, sáng nào {DOG} cũng ngồi chờ {A} trước cửa. | street | {DOG}:sit, {A}:laugh")
E("Tiệc nướng cuối tuần", "Đầu bếp nướng khét cả công viên!",
  "Tiệc nướng cuối tuần khói mù mịt mà vẫn vui hết cỡ. Cuối tuần này bạn định đi đâu chơi? Bình luận nhé!", ["#vuive"],
  "Cuối tuần, cả nhóm tổ chức tiệc nướng ở công viên. | park | {A}:talk, {B}:clap, {PANDA}:jump",
  "{A} tự nhận làm đầu bếp và nướng xiên thịt đầu tiên. | park | {A}:point, {B}:idle",
  "Khói bay mù mịt, {B} ho sặc sụa phải chạy ra xa. | park | {B}:run, {A}:surprise",
  "{PANDA} nếm thử và tuyên bố đây là món ngon nhất từng ăn. | park | {PANDA}:laugh, {A}:jump",
  "Cả nhóm ăn uống no say rồi cùng ngồi ngắm mây trôi đến tận chiều. | park | {A}:sit, {B}:sit, {PANDA}:sit")

# ============================== Mạch 4: Biệt đội thú cưng ==============================
E("Con mèo lười nhất khu phố", "Mèo lười mà vẫn thắng?",
  "Lười nhưng thông minh, Mèo Mướp thắng cuộc đua theo cách không ai ngờ. Nhà bạn có bé mèo lười nào không? Bình luận nhé!", ["#meocon"],
  "{CAT} là con mèo lười nhất khu phố, cả ngày chỉ nằm phơi nắng. | park | {CAT}:sit",
  "{DOG} rủ {CAT} chạy thi đến gốc cây bên kia đường. | park | {DOG}:jump, {CAT}:sit | {DOG}: Thi không?",
  "{DOG} chạy hết sức, còn {CAT} vẫn nằm im không nhúc nhích. | park | {DOG}:run, {CAT}:sit",
  "Đến nơi, {DOG} thấy {CAT} đã ngồi chờ sẵn ở đó từ bao giờ. | park | {DOG}:surprise, {CAT}:laugh",
  "Hóa ra {CAT} đi đường tắt qua mái nhà, còn kịp ngủ thêm một giấc. | park | {CAT}:sit, {DOG}:cry")
E("Cún Vàng nhặt bóng", "Ném bóng mà nhặt về cái gì?",
  "Ném bóng một đằng, Cún Vàng nhặt về một nẻo. Thú cưng nhà bạn có hay mang đồ lạ về không? Kể mình nghe nhé!", ["#chocon"],
  "{A} ném quả bóng thật xa cho {DOG} chạy đi nhặt. | park | {A}:point, {DOG}:run",
  "{DOG} mang về không phải quả bóng mà là một chiếc giày. | park | {DOG}:jump, {A}:surprise",
  "Lần thứ hai, {DOG} lại mang về một chiếc mũ của ai đó. | park | {DOG}:run, {A}:think",
  "Một bác đi đường chạy tới, hóa ra mũ và giày đều là của bác. | park | {A}:surprise, {DOG}:sit",
  "{A} rối rít xin lỗi, còn {DOG} thì vẫy đuôi tưởng được khen. | park | {A}:cry, {DOG}:laugh")
E("Vườn cà rốt của Thỏ", "Cà rốt mọc nhanh thế này?",
  "Một củ cà rốt mọc sau một đêm và người bạn bí mật đứng sau. Bạn từng làm điều gì bí mật để bạn mình vui chưa? Kể nhé!", ["#thocon"],
  "{RABBIT} gieo hạt giống và chờ cây lớn từng ngày. | park | {RABBIT}:sit",
  "Ngày nào {RABBIT} cũng tưới nước và hát cho cây nghe. | park | {RABBIT}:dance",
  "Một tuần trôi qua, mầm cây vẫn chưa nhú lên. | park | {RABBIT}:cry",
  "Đêm đó, {CAT} lén cắm một củ cà rốt thật to xuống đất. | park | {CAT}:walk",
  "Sáng ra {RABBIT} reo lên sung sướng, còn {CAT} nằm cười thầm. | park | {RABBIT}:jump, {CAT}:laugh")
E("Cuộc thi thú cưng", "Ngủ thôi cũng được giải nhất?",
  "Tập cả tuần không bằng một giấc ngủ dễ thương. Bạn nghĩ ai xứng đáng giải nhất? Bình luận nhé!", ["#thucung"],
  "Khu phố tổ chức cuộc thi thú cưng đáng yêu nhất. | park | {A}:talk, {DOG}:jump",
  "{DOG} tập ngồi, bắt tay và lăn tròn suốt cả buổi sáng. | park | {DOG}:sit, {A}:clap",
  "{CAT} thì chẳng tập gì, chỉ nằm ngủ trên ghế đá. | park | {CAT}:sit, {DOG}:surprise",
  "Lên sân khấu, {DOG} hồi hộp quá quên sạch các động tác. | park | {DOG}:cry, {A}:surprise",
  "Giải nhất thuộc về {CAT} vì ngủ dễ thương quá, {DOG} vẫn vỗ tay chúc mừng. | park | {CAT}:laugh, {DOG}:clap")
E("Mèo Mướp và con cá vàng", "Mèo canh cá suốt đêm?",
  "Ai cũng tưởng mèo rình ăn cá, hóa ra mèo chỉ muốn làm bạn. Thú cưng nhà bạn có thân với nhau không? Bình luận nhé!", ["#meocon"],
  "Nhà {A} mới nuôi một con cá vàng trong bể kính. | indoor | {A}:point",
  "{CAT} ngồi nhìn con cá cả ngày, mắt không hề chớp. | indoor | {CAT}:sit, {A}:think",
  "{A} lo lắng dặn {CAT}: không được ăn bạn cá đâu nhé! | indoor | {A}:talk, {CAT}:sit | {A}: Không được!",
  "Đêm đến, {A} rón rén xuống xem thì thấy {CAT} ngủ ngay cạnh bể cá. | indoor | {A}:surprise, {CAT}:sit",
  "Hóa ra {CAT} chỉ muốn làm bạn và canh giữ bạn cá suốt đêm. | indoor | {CAT}:laugh, {A}:laugh")
E("Cún Vàng sợ tắm", "Đến giờ tắm rồi, trốn đâu?",
  "Tắm cho cún là một cuộc chiến thật sự. Nhà bạn có bé nào sợ tắm không? Kể mình nghe nhé!", ["#chocon"],
  "Hôm nay là ngày tắm của {DOG}, nhưng {DOG} đã trốn biệt. | indoor | {DOG}:run",
  "{A} tìm khắp nhà, cuối cùng thấy {DOG} nấp dưới gầm giường. | indoor | {A}:point, {DOG}:sit",
  "{A} dụ dỗ bằng một miếng bánh thơm phức. | indoor | {A}:talk, {DOG}:think",
  "{DOG} chui ra ăn bánh, liền bị {A} bế thẳng vào chậu nước. | indoor | {DOG}:surprise, {A}:laugh",
  "Tắm xong, {DOG} vẩy nước làm {A} ướt sũng từ đầu đến chân. | indoor | {DOG}:jump, {A}:cry")
E("Gấu trúc trông thú cưng", "Trông thú cưng một buổi thôi mà!",
  "Trông thú cưng giúp bạn một buổi mà như trải qua một trận chiến. Bạn từng trông thú cưng giúp ai chưa? Kể nhé!", ["#thucung"],
  "{A} đi vắng nên nhờ {PANDA} trông {CAT} và {DOG} một buổi. | indoor | {A}:wave, {PANDA}:talk",
  "Vừa quay đi, {CAT} và {DOG} đã đuổi nhau chạy khắp phòng. | indoor | {CAT}:run, {DOG}:run, {PANDA}:surprise",
  "{PANDA} chạy theo can ngăn nhưng trượt chân ngã nhào. | indoor | {PANDA}:fall, {CAT}:surprise",
  "{PANDA} nghĩ ra một cách: mở túi kẹo chia đều cho cả hai. | indoor | {PANDA}:think, {DOG}:jump",
  "Khi {A} về, cả ba đang ngủ ngon lành trên ghế. | indoor | {PANDA}:sit, {CAT}:sit, {DOG}:sit")
E("Thám tử Thỏ Bông", "Ai lấy khúc xương của Cún?",
  "Thám tử Thỏ Bông phá án và thủ phạm không ai ngờ tới. Bạn đoán đúng không? Bình luận nhé!", ["#thocon"],
  "{DOG} làm mất khúc xương yêu thích, buồn rầu cả buổi sáng. | park | {DOG}:cry",
  "{RABBIT} tuyên bố sẽ phá vụ án này trong một buổi sáng. | park | {RABBIT}:point, {DOG}:surprise",
  "{RABBIT} lần theo dấu chân trên đất đến tận bụi cây. | park | {RABBIT}:walk, {DOG}:walk",
  "Trong bụi cây là {CAT} đang ngủ, nhưng khúc xương không có ở đó. | park | {CAT}:sit, {RABBIT}:think",
  "Hóa ra chính {DOG} giấu xương ở gốc cây từ hôm qua rồi quên mất. | park | {DOG}:laugh, {RABBIT}:laugh")
E("Biệt đội cứu mèo", "Cứu mèo mà người lại kẹt!",
  "Đi cứu mèo mà chính mình cũng cần được cứu. Bạn từng giải cứu thú cưng nào chưa? Kể mình nghe nhé!", ["#meocon"],
  "{CAT} trèo lên cây cao rồi không dám xuống. | park | {CAT}:cry",
  "{DOG} sủa ầm ĩ gọi cả khu phố đến giúp. | park | {DOG}:jump, {CAT}:cry",
  "{A} trèo lên cứu nhưng chính {A} cũng bị kẹt lại. | park | {A}:cry, {CAT}:surprise",
  "{PANDA} đến nơi, ôm gốc cây rung thật mạnh. | park | {PANDA}:jump, {A}:surprise",
  "{CAT} nhảy xuống nhẹ tênh, còn {A} rơi đánh bịch vào đống lá. | park | {CAT}:laugh, {A}:fall")
E("Ngày của thú cưng", "Thú cưng cũng có ngày lễ!",
  "Một ngày để cảm ơn những người bạn bốn chân. Bạn muốn tặng thú cưng nhà mình món quà gì? Bình luận nhé!", ["#thucung"],
  "Hôm nay {A} tổ chức một bữa tiệc nhỏ cho các bạn thú cưng. | park | {A}:talk",
  "{CAT} được tặng một con cá, {DOG} được tặng một quả bóng mới. | park | {CAT}:jump, {DOG}:jump",
  "{RABBIT} nhận được cả một giỏ cà rốt to. | park | {RABBIT}:laugh, {A}:clap",
  "Cả ba bạn cùng quấn quýt bên {A} không rời. | park | {CAT}:run, {DOG}:run, {A}:laugh",
  "{A} cười và nói cảm ơn các bạn đã làm khu phố vui hơn mỗi ngày. | park | {A}:laugh, {DOG}:jump | {A}: Cảm ơn nhé!")

# ============================== Mạch 5: Mùa đông đến ==============================
E("Chung một chiếc ô", "Một chiếc ô cho hai người?",
  "Trời mưa chỉ có một chiếc ô nhỏ, nhường nhau mãi rồi cùng ướt. Bạn có người bạn nào hay nhường bạn như vậy không? Tag nhé!", ["#vuive"],
  "Trời đổ mưa to, {A} và {B} chỉ có một chiếc ô nhỏ. | rain | {A}:surprise, {B}:surprise",
  "Hai bạn nhường nhau chiếc ô, ai cũng muốn bạn mình được che. | rain | {A}:talk, {B}:talk",
  "Cuối cùng cả hai đứng chung, mỗi người ướt một bên vai. | rain | {A}:laugh, {B}:laugh",
  "{PANDA} đi ngang qua, giơ chiếc lá sen to tướng che cho cả hai. | rain | {PANDA}:wave, {A}:surprise",
  "Ba bạn đi chung dưới lá sen, hát vang suốt đường về. | rain | {A}:dance, {B}:dance, {PANDA}:dance")
E("Vũng nước sau mưa", "Nhảy qua vũng nước nổi không?",
  "Nhảy qua vũng nước tưởng dễ mà khó. Hồi nhỏ bạn có hay nghịch nước mưa không? Bình luận nhé!", ["#haihuoc"],
  "Sau cơn mưa, trên đường có một vũng nước rất to. | rain | {A}:point",
  "{A} lấy đà nhảy thật xa để vượt qua vũng nước. | rain | {A}:jump",
  "Nhảy chưa tới, {A} rơi tõm ngay giữa vũng nước. | rain | {A}:fall",
  "{DOG} tưởng là trò chơi nên cũng nhảy ùm theo. | rain | {DOG}:jump, {A}:surprise",
  "Hai bạn lấm lem từ đầu đến chân nhưng cười vang cả xóm. | rain | {A}:laugh, {DOG}:laugh")
E("Năm chiếc áo khoác", "Mặc năm cái áo một lúc?",
  "Trời lạnh là phải mặc thật nhiều áo, nhưng năm cái thì hơi nhiều. Bạn sợ lạnh đến mức nào? Bình luận nhé!", ["#gautruc"],
  "Trời trở lạnh, {PANDA} mặc năm cái áo khoác chồng lên nhau. | winter | {PANDA}:walk",
  "{PANDA} tròn xoe, đi đứng lạch bạch rất buồn cười. | winter | {PANDA}:walk, {A}:laugh",
  "{A} rủ {PANDA} chơi đuổi bắt cho người ấm lên. | winter | {A}:run, {PANDA}:run",
  "{PANDA} chạy được vài bước thì ngã lăn tròn trên tuyết. | winter | {PANDA}:fall, {A}:surprise",
  "Cởi bớt áo ra, {PANDA} chạy nhanh vèo vèo, bỏ xa cả {A}. | winter | {PANDA}:run, {A}:surprise")
E("Người tuyết mất mũi", "Mũi người tuyết đâu rồi?",
  "Đắp người tuyết xong thì cái mũi cà rốt biến mất bí ẩn. Bạn đoán ra thủ phạm chưa? Bình luận nhé!", ["#thocon"],
  "Tuyết rơi trắng xóa, {A} và {B} quyết định đắp người tuyết. | winter | {A}:jump, {B}:clap",
  "Hai bạn lăn những khối tuyết thật to và chồng lên nhau. | winter | {A}:walk, {B}:walk",
  "{B} gắn một củ cà rốt làm mũi cho người tuyết thật đáng yêu. | winter | {B}:point, {A}:clap",
  "Chớp mắt một cái, củ cà rốt đã biến mất không dấu vết. | winter | {B}:surprise, {A}:surprise",
  "Hóa ra {RABBIT} đứng sau gốc cây, đang nhai cà rốt ngon lành. | winter | {RABBIT}:laugh, {B}:cry")
E("Trận ném tuyết", "Ném tuyết mà tự đè mình!",
  "Trận ném tuyết có cái kết không ai ngờ. Bạn muốn chơi ném tuyết một lần không? Tag người bạn muốn rủ nhé!", ["#haihuoc"],
  "{A}, {B} và {PANDA} chia phe chơi ném tuyết. | winter | {A}:talk, {B}:talk, {PANDA}:jump",
  "{A} ném trúng ngay mũi {PANDA}, cả nhóm cười ầm lên. | winter | {A}:point, {PANDA}:surprise, {B}:laugh",
  "{PANDA} nặn một khối tuyết to bằng cả cái bàn để trả đũa. | winter | {PANDA}:think",
  "Chưa kịp ném, khối tuyết đã lăn ngược đè lên chính {PANDA}. | winter | {PANDA}:fall, {A}:surprise",
  "{A} và {B} cùng kéo bạn ra, cả ba nằm lăn trên tuyết cười mãi. | winter | {A}:laugh, {B}:laugh, {PANDA}:laugh")
E("Ly cà phê sưởi ấm", "Ngày lạnh có ai gõ cửa?",
  "Ngày lạnh, một ly cà phê nóng và một người bạn là đủ ấm. Bạn thích uống gì vào mùa lạnh? Bình luận nhé!", ["#vuive"],
  "Sáng lạnh giá, {A} pha một ly cà phê thật nóng. | indoor | {A}:talk",
  "{A} vừa định uống thì nghe tiếng gõ cửa. | indoor | {A}:surprise",
  "Là {B} đến chơi, đang run cầm cập vì lạnh. | indoor | {B}:cry, {A}:surprise",
  "{A} đưa ngay ly cà phê nóng cho bạn sưởi ấm. | indoor | {A}:wave, {B}:laugh",
  "Hai bạn ngồi bên cửa sổ, vừa uống vừa ngắm tuyết rơi. | indoor | {A}:sit, {B}:sit")
E("Cái hắt xì thần thánh", "Hắt xì làm bay cả tô cháo!",
  "Một cái hắt xì làm bay cả tô cháo và màn cứu nguy ngoạn mục. Bạn hay bị cảm vào mùa lạnh không? Giữ ấm nhé!", ["#haihuoc"],
  "{B} bị cảm, nằm trên giường hắt xì liên tục. | indoor | {B}:sit",
  "{A} nấu một tô cháo nóng mang sang cho bạn. | indoor | {A}:walk, {B}:sit",
  "{B} hắt xì một cái thật to, tô cháo bay vọt lên cao. | indoor | {B}:surprise, {A}:surprise",
  "{A} nhanh tay đỡ được tô cháo, không đổ một giọt. | indoor | {A}:jump, {B}:surprise",
  "{B} vỗ tay khen bạn giỏi như siêu nhân, rồi lại hắt xì thêm cái nữa. | indoor | {B}:clap, {A}:laugh")
E("Gấu trúc ngủ đông", "Gấu trúc ngủ đông được bao lâu?",
  "Kế hoạch ngủ đông kéo dài đúng một tiếng rưỡi. Bạn có muốn ngủ một mạch hết mùa đông không? Bình luận nhé!", ["#gautruc"],
  "{PANDA} tuyên bố sẽ ngủ đông giống họ hàng nhà gấu. | indoor | {PANDA}:talk",
  "{PANDA} chuẩn bị thật nhiều táo rồi kéo chăn kín người. | indoor | {PANDA}:sit",
  "Mới ngủ được mười phút, bụng {PANDA} đã kêu ọt ọt. | indoor | {PANDA}:cry",
  "{PANDA} ăn hết sạch giỏ táo rồi lại nằm xuống ngủ tiếp. | indoor | {PANDA}:sit",
  "Cuối cùng {PANDA} chỉ ngủ đông được một tiếng rưỡi rồi chạy đi chơi. | indoor | {PANDA}:run")
E("Áo mưa của Cún Vàng", "Mặc áo mưa mà vẫn lấm lem?",
  "Mặc áo mưa rồi mà vẫn lấm lem từ đầu đến chân. Thú cưng nhà bạn có mê nghịch nước không? Bình luận nhé!", ["#chocon"],
  "Trời mưa, {A} mua cho {DOG} một chiếc áo mưa màu vàng. | rain | {A}:talk, {DOG}:jump",
  "{DOG} thích quá, mặc áo mưa chạy khắp xóm khoe mọi người. | rain | {DOG}:run, {A}:laugh",
  "Gặp vũng nước, {DOG} lăn lộn vui sướng không muốn về. | rain | {DOG}:dance, {A}:surprise",
  "{A} gọi mãi mà {DOG} vẫn không chịu về nhà. | rain | {A}:cry, {DOG}:jump",
  "Về đến nhà, áo mưa thì sạch tinh còn {DOG} thì bùn đất bám đầy. | rain | {DOG}:laugh, {A}:cry")
E("Đêm lạnh có bạn", "Đêm lạnh nhất mùa đông!",
  "Đêm lạnh nhất mùa đông nhưng ấm áp nhất vì có bạn bè. Bạn muốn cùng ai qua đêm lạnh? Tag người đó nhé!", ["#vuive"],
  "Đêm lạnh nhất mùa đông, khu phố lại bị mất điện tối om. | night | {A}:surprise",
  "{A} mang theo ly trà sữa nóng sang nhà {PANDA} cho đỡ lạnh. | night | {A}:walk, {PANDA}:wave",
  "{B} và {RABBIT} cũng lần lượt kéo đến gõ cửa. | night | {B}:walk, {RABBIT}:walk, {PANDA}:surprise",
  "Cả nhóm ngồi sát nhau kể chuyện ma, ai cũng vừa sợ vừa thích. | night | {A}:talk, {B}:cry, {PANDA}:laugh",
  "Khi có điện lại, cả nhóm đã ngủ ngon lành tựa vào nhau. | night | {A}:sit, {B}:sit, {PANDA}:sit")

# ============================== Mạch 6: Chờ Noel và cuối năm ==============================
E("Lá thư gửi ông già Noel", "Xin ông già Noel món gì?",
  "Lá thư xin quà Noel và điều ước khiến ai cũng ấm lòng. Năm nay bạn muốn xin ông già Noel điều gì? Bình luận nhé!", ["#vuive"],
  "Gần đến Noel, {A} ngồi viết thư xin quà ông già Noel. | indoor | {A}:think",
  "{A} viết đi viết lại, danh sách dài đến tận ba tờ giấy. | indoor | {A}:talk",
  "{B} đọc trộm rồi cười: toàn là kẹo với kẹo thôi à! | indoor | {B}:laugh, {A}:surprise | {B}: Toàn kẹo!",
  "{A} đỏ mặt, gạch hết và viết lại đúng một dòng. | indoor | {A}:cry, {B}:think",
  "Dòng chữ ghi: con xin cho bạn bè con luôn vui vẻ. | indoor | {A}:laugh, {B}:clap")
E("Trang trí cây thông", "Ai gắn được ngôi sao?",
  "Gắn ngôi sao lên đỉnh cây thông mà ngã nhào vào tuyết. Nhà bạn đã trang trí Noel chưa? Khoe mình với nhé!", ["#vuive"],
  "Cả nhóm cùng nhau trang trí cây thông Noel cho khu phố. | winter | {A}:jump, {B}:clap, {PANDA}:jump",
  "{A} trèo lên thang để gắn ngôi sao trên đỉnh. | winter | {A}:point, {B}:idle",
  "{PANDA} đứng dưới giữ thang nhưng lại mải ăn kẹo. | winter | {PANDA}:sit, {A}:surprise",
  "Cái thang lung lay, {A} ngã nhào xuống đống tuyết. | winter | {A}:fall, {B}:surprise",
  "Ngôi sao vẫn nằm gọn trên tay {A}, cả nhóm vỗ tay rần rần. | winter | {A}:laugh, {B}:clap, {PANDA}:clap")
E("Món quà bí mật", "Bốc thăm tặng quà, trúng ai?",
  "Món quà Noel tự tay làm luôn là món quà quý nhất. Bạn thích quà mua hay quà tự làm? Bình luận nhé!", ["#vuive"],
  "Cả nhóm bốc thăm tặng quà bí mật cho đêm Noel. | indoor | {A}:talk, {B}:talk",
  "{A} bốc trúng tên {PANDA} và đau đầu không biết tặng gì. | indoor | {A}:think, {B}:laugh",
  "{A} quyết định tự tay gói một hộp quà thật đẹp. | indoor | {A}:jump",
  "{PANDA} mở hộp quà ra, bên trong là bức tranh vẽ cả nhóm. | indoor | {PANDA}:surprise, {A}:clap",
  "{PANDA} cảm động rưng rưng, nói đây là món quà quý nhất. | indoor | {PANDA}:cry, {A}:laugh")
E("Đêm Giáng sinh", "Thức đêm chờ ông già Noel!",
  "Thức cả đêm chờ ông già Noel và món quà nhắc khéo. Đêm Noel bạn có thức khuya không? Bình luận nhé!", ["#vuive"],
  "Đêm Giáng sinh, {A} quyết thức để gặp ông già Noel. | night | {A}:sit",
  "{A} ngồi canh bên cửa sổ, mắt cứ díp lại vì buồn ngủ. | night | {A}:sit",
  "Bỗng có tiếng động, {A} giật mình chạy ra xem. | night | {A}:run",
  "Hóa ra là {CAT} đang nghịch hộp quà trước cửa. | night | {CAT}:jump, {A}:surprise",
  "Mở hộp ra, {A} thấy một chiếc đồng hồ báo thức kèm tờ giấy dặn: ngủ sớm nhé! | night | {A}:laugh, {CAT}:laugh")
E("Dọn nhà cuối năm", "Dọn phòng mà càng bừa hơn?",
  "Dọn nhà cuối năm mà tìm thấy đồ chơi cũ thì coi như xong. Bạn đã dọn nhà đón năm mới chưa? Bình luận nhé!", ["#vuive"],
  "Cuối năm, {A} quyết định dọn dẹp căn phòng bừa bộn của mình. | indoor | {A}:talk",
  "{A} tìm thấy dưới gầm giường cả đống đồ chơi cũ. | indoor | {A}:surprise",
  "Thay vì dọn, {A} ngồi chơi lại từng món suốt buổi chiều. | indoor | {A}:sit",
  "{B} sang rủ đi chơi thì thấy phòng còn bừa hơn lúc trước. | indoor | {B}:surprise, {A}:laugh",
  "Hai bạn xắn tay áo dọn cùng nhau, chỉ mười phút là xong. | indoor | {A}:jump, {B}:jump")
E("Kế hoạch năm mới", "Hứa tập thể dục được mấy ngày?",
  "Kế hoạch năm mới hăng hái được đúng hai ngày. Năm mới bạn có kế hoạch gì? Bình luận để mình cùng cố gắng nhé!", ["#vuive"],
  "{A} hứa năm mới sẽ dậy sớm tập thể dục mỗi ngày. | indoor | {A}:point",
  "Ngày đầu tiên, {A} dậy từ năm giờ sáng, nâng tạ hăng hái. | indoor | {A}:jump",
  "Ngày thứ hai, {A} dậy lúc bảy giờ, nâng tạ được đúng ba cái. | indoor | {A}:sit",
  "Ngày thứ ba, đồng hồ báo thức reo mãi mà {A} vẫn ngủ say. | indoor | {A}:sit",
  "{A} tự an ủi: ít nhất mình cũng đã bắt đầu, vậy là giỏi rồi! | indoor | {A}:laugh")
E("Đếm ngược năm mới", "Đếm ngược mà lại ngủ quên?",
  "Chờ mãi đến giây phút đếm ngược thì lại ngủ gật. Bạn đón năm mới ở đâu? Bình luận nhé!", ["#vuive"],
  "Đêm cuối năm, cả nhóm hẹn nhau ra công viên đếm ngược. | night | {A}:walk, {B}:walk, {PANDA}:walk",
  "{PANDA} mang theo một giỏ táo để ăn trong lúc chờ. | night | {PANDA}:jump, {A}:laugh",
  "Chờ mãi, {PANDA} ăn hết sạch giỏ táo rồi ngủ gật. | night | {PANDA}:sit, {B}:point",
  "Đến giây cuối cùng, {A} và {B} hét lên chúc mừng năm mới. | night | {A}:jump, {B}:jump",
  "{PANDA} bật dậy hét theo, nhưng lại hét nhầm thành chúc ngủ ngon! | night | {PANDA}:surprise, {A}:laugh, {B}:laugh")
E("Điều ước đầu năm", "Điều ước bị gió thổi bay!",
  "Viết điều ước đầu năm và cơn gió nghịch ngợm. Điều ước năm nay của bạn là gì? Bình luận nhé!", ["#vuive"],
  "Ngày đầu năm, mỗi bạn viết một điều ước vào tờ giấy nhỏ. | park | {A}:think, {B}:think, {PANDA}:think",
  "{B} ước năm nay sẽ bớt mít ướt, không khóc nhè nữa. | park | {B}:talk, {A}:clap",
  "{PANDA} ước có thật nhiều trúc và thật nhiều bạn bè. | park | {PANDA}:jump, {B}:laugh",
  "Đến lượt {A}, gió thổi bay tờ giấy lên tận ngọn cây. | park | {A}:surprise, {B}:surprise",
  "{B} vừa thấy vậy đã òa khóc, điều ước bớt mít ướt hỏng ngay ngày đầu. | park | {B}:cry, {A}:laugh, {PANDA}:laugh")
E("Album kỷ niệm", "Nhìn lại một năm vui nhộn!",
  "Nhìn lại ảnh cũ mới thấy cả nhóm đã thân nhau đến thế. Bạn muốn cảm ơn người bạn nào trong năm qua? Tag người đó nhé!", ["#vuive"],
  "{A} lật lại những tấm ảnh trên điện thoại từ ngày đầu quen nhau. | indoor | {A}:sit",
  "Có tấm {PANDA} ngủ gật, có tấm {B} khóc nhè, có tấm ai cũng lấm lem. | indoor | {A}:laugh",
  "{A} gọi cả nhóm sang xem cùng, ai cũng cười đến đau bụng. | indoor | {A}:laugh, {B}:laugh, {PANDA}:laugh",
  "{B} bỗng rưng rưng vì nhận ra cả nhóm đã thân nhau từ lúc nào. | indoor | {B}:cry, {A}:think",
  "Cả nhóm hứa sẽ có thêm thật nhiều kỷ niệm vui trong năm mới. | indoor | {A}:clap, {B}:clap, {PANDA}:clap")
E("Hẹn gặp mùa sau", "Ai sẽ là hàng xóm mới?",
  "Mùa 1 khép lại, một nhân vật bí ẩn vừa đến khu phố. Bạn đoán đó là ai? Bình luận dự đoán của bạn nhé!", ["#vuive"],
  "Một năm vui nhộn ở khu phố của {A} sắp khép lại. | street | {A}:wave",
  "{A}, {B} và {PANDA} đứng ngắm khu phố đã trở nên thân quen. | street | {A}:idle, {B}:idle, {PANDA}:idle",
  "Bỗng một chiếc xe buýt lạ dừng ngay đầu ngõ. | street | {A}:surprise, {B}:surprise, {PANDA}:surprise",
  "Từ trên xe, một nhân vật bí ẩn bước xuống và vẫy tay chào. | street | {PANDA}:point, {A}:think",
  "Ai sẽ là hàng xóm mới? Hẹn gặp lại các bạn trong mùa hai của Que Tếu! | street | {A}:laugh, {B}:laugh, {PANDA}:wave")
