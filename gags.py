"""Thư viện truyện hài ngắn VIẾT SẴN cho kênh hoạt hình người que.

Vì sao có thư viện này: model AI nhỏ (4B) tự bịa truyện bằng tiếng Việt lúc hay lúc dở, hay ra câu vô nghĩa
(vd "nhảy vọt qua sập nước đen ngòm"). Truyện viết tay thì câu chữ luôn tự nhiên, có mở đầu - rắc rối - kết bất ngờ,
và hình vẽ (hành động, biểu tượng cảm xúc) được chọn sẵn cho khớp lời kể.

Mỗi truyện 5 cảnh, mỗi dòng:  lời kể | nền | Tên:hành động, Tên:hành động | Tên: câu thoại (có thể bỏ)
Nhân vật dùng ô giữ chỗ: {A} {B} (người) và {CAT} {DOG} {PANDA} {RABBIT} (con vật), được thay bằng DÀN NHÂN VẬT CỐ ĐỊNH
bên dưới để kênh có nhân vật quen thuộc, người xem nhớ và quay lại."""
import random

# Dàn nhân vật cố định của kênh. Tên có chữ mèo/gấu/thỏ/chó thì chương trình tự vẽ thành đúng con vật.
CAST = {"A": "Tí Tếu", "B": "Mít Ướt", "PANDA": "Gấu Trúc Bông", "CAT": "Mèo Mướp", "DOG": "Cún Vàng", "RABBIT": "Thỏ Bông",
        "NA": "Bé Na", "BV": "Bác Bảo Vệ", "GV": "Cô Giáo Hoa", "NOI": "Ông Nội",
        "FOX": "Cáo Láu Cá", "TIGER": "Hổ Con Ham Ăn", "MOUSE": "Chuột Nhắt Tí", "PIG": "Heo Mập"}
# Tên đầy đủ có chữ trùng từ khoá của chương trình vẽ (Cún VÀNG -> biểu tượng tiền, Cáo Láu CÁ -> vẽ con cá, Hổ Con Ham ĂN,
# Chuột Nhắt TÍ ...). Trong LỜI KỂ dùng tên gọi ngắn; phần nhân vật/thoại vẫn dùng tên đầy đủ.
NARR_SHORT = {"DOG": "Cún", "FOX": "Cáo", "TIGER": "Hổ Con", "MOUSE": "Chuột Nhắt"}
CAST_COLORS = {"tí tếu": "blue", "mít ướt": "red", "bé na": "pink", "bác bảo vệ": "gray", "cô giáo hoa": "purple", "ông nội": "green"}

GAGS = [
    {"id": "quen-o", "title": "Quên mang ô giữa trời mưa", "hook": "Quên ô giữa trời mưa, làm sao?",
     "caption": "Mưa đổ ập xuống mà quên mang ô, tưởng được cứu thì cái ô lại thủng lỗ chỗ. Nếu là bạn, bạn sẽ làm gì? Kể mình nghe với nhé!",
     "tags": ["#haihuoc"], "lines": [
         "Trời đang nắng đẹp, bỗng mưa ập xuống mà {A} quên mang ô! | rain | {A}:surprise",
         "{A} che đầu bằng tờ báo, chạy thục mạng tìm chỗ trú. | rain | {A}:run",
         "Tờ báo ướt nhũn, rách tơi tả, {A} đành đứng khóc dở mếu dở. | rain | {A}:cry",
         "Đúng lúc đó, {B} chạy tới, giơ cao một chiếc ô to đùng. | rain | {B}:wave, {A}:jump | {B}: Vào đây nè!",
         "Hai bạn chui vào ô, nhìn lên mới thấy ô thủng lỗ chỗ như cái rổ! | rain | {A}:surprise, {B}:laugh"]},
    {"id": "meo-hop-giay", "title": "Mèo và chiếc hộp giấy", "hook": "Mua hộp to thế này làm gì?",
     "caption": "Mua hộp mới cho mèo thì mèo chỉ thích cái hộp cũ. Nhà bạn có bé mèo nào như vậy không?",
     "tags": ["#meocon"], "lines": [
         "{A} mua về một chiếc hộp giấy thật to để đựng đồ. | indoor | {A}:talk",
         "Chưa kịp mở ra thì {CAT} đã nhảy tót vào trong hộp. | indoor | {CAT}:jump, {A}:surprise",
         "{A} nài nỉ {CAT} ra ngoài nhưng bé nhất quyết không chịu. | indoor | {A}:talk, {CAT}:sit | {A}: Ra đây nào!",
         "{A} nghĩ ra ý hay: mua thêm hộp mới tinh cho {CAT}. | indoor | {A}:think",
         "Vậy mà {CAT} vẫn ngủ trong hộp cũ, hộp mới thì bỏ không. | indoor | {CAT}:sit, {A}:cry"]},
    {"id": "nin-cuoi", "title": "Thử thách nín cười", "hook": "Ai cười trước là thua!",
     "caption": "Thử thách nín cười: ai cười trước là thua. Bạn nhịn được bao lâu? Tag người hay cười nhất nhà bạn nhé!",
     "tags": ["#haihuoc"], "lines": [
         "{A} thách {B} chơi trò nín cười: ai cười trước là thua. | park | {A}:point, {B}:talk | {B}: Chơi luôn!",
         "{A} làm mặt hề thật xấu nhưng {B} vẫn nghiêm túc như tượng. | park | {A}:dance, {B}:idle",
         "{A} nhảy múa tưng bừng quanh {B}, còn {B} cắn môi cố nhịn. | park | {A}:dance, {B}:idle",
         "Bỗng {A} vấp phải hòn đá và ngã nhào xuống đất. | park | {A}:fall, {B}:surprise",
         "{B} bật cười ha hả, {A} cũng cười ngặt nghẽo, cả hai cùng thua. | park | {A}:laugh, {B}:laugh"]},
    {"id": "bai-kiem-tra", "title": "Bài kiểm tra bất ngờ", "hook": "Thi mà chưa học bài?!",
     "caption": "Bài kiểm tra bất ngờ mà chưa học gì cả! Bạn đã bao giờ may mắn như bạn này chưa? Kể mình nghe nhé!",
     "tags": ["#haihuoc"], "lines": [
         "Cô giáo phát bài kiểm tra bất ngờ, mà {A} chưa học bài nào. | indoor | {A}:surprise",
         "{A} liếc sang thì thấy {B} đang viết lia lịa. | indoor | {A}:think, {B}:idle",
         "Thế là {A} nghĩ ra một cách: nhắm mắt lại và chọn đáp án bừa. | indoor | {A}:think",
         "Điểm số được công bố: {A} được điểm mười, may mắn đến khó tin. | indoor | {A}:jump, {B}:surprise",
         "{B} há hốc mồm vì ghen tị, còn {A} cười toe cả ngày. | indoor | {A}:laugh, {B}:cry"]},
    {"id": "gau-truc-tuyet", "title": "Gấu trúc gặp tuyết lần đầu", "hook": "Gấu trúc gặp tuyết lần đầu!",
     "caption": "Lần đầu thấy tuyết, bé gấu trúc phấn khích hết cỡ. Bạn thích mùa đông hay mùa hè hơn? Bình luận cho mình biết nhé!",
     "tags": ["#gautruc"], "lines": [
         "{PANDA} thấy tuyết rơi lần đầu liền ngạc nhiên hét lên. | winter | {PANDA}:surprise",
         "{PANDA} chạy ra sân nhưng trượt chân ngã nhào trên tuyết. | winter | {PANDA}:fall, {B}:surprise",
         "{B} cười ngặt nghẽo khi thấy bạn lăn tròn như quả bóng. | winter | {B}:laugh, {PANDA}:cry",
         "{PANDA} nghĩ ra trò mới: cả hai cùng lăn thật nhanh xuống dốc. | winter | {PANDA}:think, {B}:talk | {B}: Chơi thôi!",
         "Cả hai lăn xuống dốc và la hét vui vẻ vang cả khu phố. | winter | {PANDA}:laugh, {B}:laugh"]},
    {"id": "ca-cua-meo", "title": "Cá của mèo", "hook": "Cá của tôi đâu rồi?!",
     "caption": "Mèo và chó giành nhau một miếng cá, ai ngờ kết thúc lại thân nhau hơn. Nhà bạn có cặp đôi chó mèo như thế không?",
     "tags": ["#meocon", "#chocon"], "lines": [
         "{CAT} ngửi thấy mùi cá thơm từ nhà bếp và nghĩ ngay đến bữa tối. | indoor | {CAT}:think",
         "{DOG} lén ăn trộm miếng cá rồi bỏ chạy thật nhanh ra ngoài. | indoor | {DOG}:run, {CAT}:surprise | {CAT}: Cá của tôi!",
         "{CAT} đuổi theo khắp nhà nhưng chạy mãi không kịp. | indoor | {CAT}:run, {DOG}:run",
         "Bỗng {DOG} vấp ngã nhào, miếng cá văng ra trước mặt {CAT}. | indoor | {DOG}:fall, {CAT}:surprise",
         "{CAT} chia đôi miếng cá cho {DOG}, từ đó hai bạn thân nhau mãi. | indoor | {CAT}:laugh, {DOG}:laugh"]},
    {"id": "dua-voi-bong", "title": "Chạy đua với cái bóng", "hook": "Chạy đua với cái bóng!",
     "caption": "Chạy nhanh đến mấy cũng không thoát được cái bóng. Bạn có cách nào thắng nó không? Cho mình biết nhé!",
     "tags": ["#haihuoc"], "lines": [
         "{A} thách đua chạy với chính cái bóng của mình. | park | {A}:point",
         "{A} chạy hết tốc lực nhưng cái bóng vẫn bám sát phía sau. | park | {A}:run",
         "{A} nhảy lên, cái bóng cũng nhảy lên, thật là tức quá. | park | {A}:jump",
         "{A} nghĩ ra một cách: chạy thẳng vào bóng râm của cây to. | park | {A}:think",
         "Vào bóng râm thì cái bóng biến mất, {A} reo lên: Mình thắng rồi! | park | {A}:laugh"]},
    {"id": "to-mi-nong", "title": "Tô mì nóng bỏng lưỡi", "hook": "Tô mì này nóng cỡ nào?",
     "caption": "Mì vừa nấu xong nóng bỏng lưỡi mà ai cũng muốn ăn ngay, rồi mì bay thẳng lên trần nhà. Bạn có hay bị bỏng lưỡi như vậy không?",
     "tags": ["#vuive"], "lines": [
         "{A} nấu một tô mì thơm lừng rồi gọi {B} sang ăn chung. | indoor | {A}:talk, {B}:walk",
         "{B} húp ngay một ngụm lớn, nóng quá nhảy dựng lên. | indoor | {B}:jump, {A}:laugh",
         "{A} cười ngặt nghẽo, bảo: phải thổi cho nguội chứ! | indoor | {A}:laugh, {B}:point",
         "{B} hít một hơi thật sâu rồi thổi, mì bay tung lên trần nhà. | indoor | {B}:surprise, {A}:surprise",
         "Mì rơi xuống đầu {A} như cái mũ, hai bạn cười quên cả đói. | indoor | {A}:laugh, {B}:laugh"]},
    {"id": "hop-qua", "title": "Hộp quà bí ẩn có bao nhiêu lớp", "hook": "Hộp quà này có bao nhiêu lớp?",
     "caption": "Một hộp quà bí ẩn trước cửa, mở mãi vẫn còn hộp nhỏ hơn. Bạn đoán trong hộp cuối cùng có gì? Bình luận nhé!",
     "tags": ["#meocon"], "lines": [
         "{A} thấy một hộp quà bí ẩn đặt trước cửa nhà. | street | {A}:surprise",
         "{A} lắc nhẹ hộp quà, bên trong có tiếng kêu lạ. | street | {A}:think",
         "Mở ra, bên trong lại là một hộp nhỏ hơn, rồi một hộp nữa! | street | {A}:surprise",
         "Hộp thứ mười bé bằng quả trứng, {A} run run mở nắp. | street | {A}:think",
         "Bên trong là {CAT} bé xíu, vừa thấy {A} đã kêu meo thật to. | street | {CAT}:jump, {A}:laugh"]},
    {"id": "ngu-som", "title": "Hứa đi ngủ sớm", "hook": "Hứa ngủ sớm mà không ngủ nổi?",
     "caption": "Hẹn đi ngủ sớm nhưng đầu óc cứ nghĩ lung tung. Bạn có hay thức khuya như vậy không? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "Tối nay {A} hứa với bản thân sẽ đi ngủ thật sớm. | indoor | {A}:talk",
         "Vừa nằm xuống, {A} chợt nhớ ra mình chưa đóng cửa sổ. | indoor | {A}:think",
         "Đóng cửa sổ xong, {A} lại nhớ ra mình chưa uống nước. | indoor | {A}:walk",
         "Uống nước xong, {A} lại nghĩ ra một trò chơi mới để thử ngay. | indoor | {A}:jump",
         "Đến khi trời sáng, {A} vẫn chưa chợp mắt được phút nào. | indoor | {A}:cry"]},
    {"id": "tho-ca-rot", "title": "Củ cà rốt biến mất", "hook": "Củ cà rốt đi đâu mất rồi?",
     "caption": "Củ cà rốt cuối cùng cứ biến mất một cách bí ẩn. Bạn đoán xem ai là thủ phạm? Bình luận nhé!",
     "tags": ["#thocon"], "lines": [
         "{RABBIT} cất củ cà rốt cuối cùng vào tủ để dành cho ngày mai. | indoor | {RABBIT}:walk",
         "Sáng ra, {RABBIT} mở tủ thì thấy củ cà rốt đã biến mất. | indoor | {RABBIT}:surprise",
         "{RABBIT} nghi ngờ {B}, vì {B} cứ tránh ánh mắt của bạn. | indoor | {RABBIT}:point, {B}:idle",
         "{B} đỏ mặt thú nhận là đã ăn thử một miếng nhỏ. | indoor | {B}:cry, {RABBIT}:think",
         "{RABBIT} bật cười rồi chia đôi phần còn lại cho cả hai cùng ăn. | indoor | {RABBIT}:laugh, {B}:laugh"]},
    {"id": "xe-buyt", "title": "Chuyến xe buýt cuối cùng", "hook": "Chuyến xe buýt cuối cùng!",
     "caption": "Chạy đuổi theo chuyến xe buýt cuối cùng của đêm, bạn đã thử bao giờ chưa? Kể mình nghe nhé!",
     "tags": ["#vuive"], "lines": [
         "Đêm khuya, {A} thấy chuyến xe buýt cuối cùng đang chuẩn bị chạy. | night | {A}:surprise",
         "{A} hớt hải chạy thật nhanh đuổi theo chiếc xe. | night | {A}:run",
         "{A} vừa chạy vừa vẫy tay gọi nhưng xe vẫn không dừng. | night | {A}:wave",
         "Bỗng {B} đứng ở trạm kế tiếp, giơ tay chặn xe lại giúp bạn. | night | {B}:wave, {A}:run | {B}: Lên nhanh đi!",
         "{A} thở hổn hển lên xe và cảm ơn {B} thật nhiều. | night | {A}:laugh, {B}:laugh"]},
    {"id": "me-goi-ten", "title": "Mẹ gọi cả họ tên", "hook": "Mẹ gọi cả họ tên là có chuyện!",
     "caption": "Khi mẹ gọi cả họ lẫn tên của bạn thì biết là có chuyện rồi đó. Bạn từng bị mẹ gọi như vậy chưa? Tag người hay bị mẹ gọi nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} đang mải chơi game thì nghe tiếng mẹ gọi từ dưới nhà. | indoor | {A}:jump",
         "Mẹ gọi cả họ lẫn tên, {A} giật mình đứng hình như bị đóng băng. | indoor | {A}:surprise",
         "{A} vội nhớ lại xem hôm nay mình đã làm gì sai. | indoor | {A}:think",
         "Nghĩ mãi không ra, {A} đành rón rén bước xuống nhà. | indoor | {A}:walk",
         "Hóa ra mẹ chỉ gọi xuống ăn cơm, {A} thở phào nhẹ nhõm. | indoor | {A}:laugh"]},
    {"id": "cuoi-thang", "title": "Cuối tháng hết tiền", "hook": "Cuối tháng rồi, ví còn gì?",
     "caption": "Cuối tháng ví chỉ còn vài đồng lẻ mà bụng thì đói. Bạn có thấy mình trong câu chuyện này không? Tag đứa bạn hay hết tiền nhé!",
     "tags": ["#vuive"], "lines": [
         "Cuối tháng, {A} mở ví ra và chỉ thấy vài đồng xu lẻ. | street | {A}:surprise",
         "{A} đứng nhìn quán mì thơm nức mà chỉ biết nuốt nước bọt. | street | {A}:think",
         "Bỗng {A} thấy dưới đất có một tờ tiền, mắt sáng rỡ lên. | street | {A}:jump",
         "{A} vừa cúi xuống nhặt thì gió thổi bay tờ tiền đi mất. | street | {A}:run",
         "Đuổi mãi mới bắt được, hóa ra đó chỉ là tờ giấy gói kẹo. | street | {A}:cry"]},
    {"id": "bao-thuc", "title": "Báo thức lần thứ năm", "hook": "Báo thức kêu lần thứ năm!",
     "caption": "Tắt báo thức lần thứ năm rồi mà vẫn chưa dậy nổi. Bạn là team dậy ngay hay team ngủ nướng? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "Báo thức reo lần đầu, {A} tắt đi rồi ngủ tiếp. | indoor | {A}:sit",
         "Báo thức reo lần hai, {A} lại tắt và kéo chăn trùm kín đầu. | indoor | {A}:sit",
         "Đến lần thứ năm, {A} bật dậy hốt hoảng vì đã trễ giờ. | indoor | {A}:surprise",
         "{A} lao đi đánh răng, thay đồ và chạy ra cửa trong một nốt nhạc. | indoor | {A}:run",
         "Ra đến nơi mới nhớ ra hôm nay là ngày chủ nhật. | indoor | {A}:cry"]},
    {"id": "nhan-tin-crush", "title": "Nhắn tin xin lỗi bạn thân", "hook": "Gõ xin lỗi mà không dám gửi!",
     "caption": "Gõ đi gõ lại một lời xin lỗi mà mãi không dám gửi, rồi gửi nhầm cả lớp. Bạn đã từng như vậy chưa? Tag người hay ngại nói xin lỗi nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} lỡ làm hỏng đồ chơi của {B} nên muốn nhắn tin xin lỗi. | indoor | {A}:think",
         "{A} gõ một câu rồi xóa, gõ câu khác lại xóa tiếp. | indoor | {A}:talk",
         "Mất cả tiếng đồng hồ, {A} mới dám bấm nút gửi. | indoor | {A}:point",
         "Gửi xong mới giật mình: tin nhắn bay thẳng vào nhóm cả lớp! | indoor | {A}:surprise",
         "Cả lớp thả tim đầy màn hình, còn {B} nhắn lại: tớ tha lỗi rồi! | indoor | {B}:laugh, {A}:laugh | {B}: Tha lỗi rồi!"]},
    {"id": "muon-tien", "title": "Bạn thân mượn bút chì mãi không trả", "hook": "Mượn bút mãi không trả thì sao?",
     "caption": "Mượn cây bút chì rồi quên luôn, nhắc khéo bằng một bức vẽ siêu cưng. Bạn sẽ nhắc bạn thân thế nào? Bình luận cách của bạn nhé!",
     "tags": ["#vuive"], "lines": [
         "{B} mượn {A} một cây bút chì, hứa mai sẽ trả. | indoor | {B}:talk, {A}:wave | {B}: Mai tớ trả!",
         "Một tuần sau, {A} vẫn chưa thấy cây bút đâu. | indoor | {A}:think, {B}:idle",
         "{A} nhắc khéo, nhưng {B} cứ gãi đầu nhìn lên trần nhà. | indoor | {A}:talk, {B}:idle",
         "{A} nghĩ ra cách: vẽ cây bút chì to đùng đặt lên bàn {B}. | indoor | {A}:think, {B}:surprise",
         "{B} đỏ mặt, trả lại cây bút cùng mười cây bút mới! | indoor | {B}:jump, {A}:laugh"]},
    {"id": "thu-hai", "title": "Sáng thứ Hai uể oải", "hook": "Sáng thứ Hai là sao nhỉ?",
     "caption": "Sáng thứ Hai mà tâm hồn vẫn đang ở cuối tuần. Bạn là người thứ mấy trong hội ghét thứ Hai? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "Sáng thứ Hai, {A} lết ra khỏi giường chậm như một con ốc sên. | indoor | {A}:walk",
         "{A} ngáp ngắn ngáp dài, mắt díp lại không mở nổi. | indoor | {A}:sit",
         "Ly cà phê vừa tới, {A} uống một hơi là tỉnh như sáo. | indoor | {A}:jump",
         "Nhưng mới mười phút sau, {A} lại ngáp dài như cũ. | indoor | {A}:sit",
         "Cuối cùng {A} đành đếm ngược xem còn mấy ngày nữa tới cuối tuần. | indoor | {A}:think"]},
    {"id": "an-gi", "title": "Ăn gì cũng được", "hook": "Ăn gì cũng được là ăn gì?",
     "caption": "Hỏi ăn gì thì trả lời gì cũng được, mà món nào đề nghị cũng bị chê. Bạn có hay như vậy không? Tag người hay nói câu này nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} hỏi {B} xem trưa nay hai đứa ăn gì. | street | {A}:talk, {B}:talk | {B}: Gì cũng được",
         "{A} đề nghị ăn phở, {B} lắc đầu: hôm qua mới ăn rồi. | street | {A}:point, {B}:idle",
         "{A} đề nghị ăn cơm, {B} chê: trời nóng thế ăn sao nổi. | street | {A}:point, {B}:idle",
         "{A} đề nghị ăn bún, {B} vẫn lắc đầu và nói chưa thấy thèm. | street | {A}:surprise, {B}:idle",
         "Rốt cuộc hai bạn đứng giữa phố, bụng kêu ọt ọt mà vẫn chưa chọn xong. | street | {A}:cry, {B}:laugh"]},
    {"id": "tu-lanh-dem", "title": "Nửa đêm mở tủ lạnh", "hook": "Nửa đêm mở tủ lạnh làm gì?",
     "caption": "Nửa đêm mở tủ lạnh dù biết trong đó chẳng có gì mới. Bạn có hay làm vậy không? Tag đứa hay đói đêm nhé!",
     "tags": ["#vuive"], "lines": [
         "Nửa đêm, {A} bỗng thấy đói bụng nên rón rén đi xuống bếp. | night | {A}:walk",
         "{A} mở tủ lạnh, ánh đèn sáng lên chiếu rọi gương mặt đầy hy vọng. | night | {A}:surprise",
         "Tủ lạnh chỉ có một hộp trứng và nửa trái chanh. | night | {A}:think",
         "{A} đóng tủ lại, đi một vòng quanh nhà rồi lại mở ra lần nữa. | night | {A}:walk",
         "Vẫn hộp trứng và nửa trái chanh, {A} đành đi ngủ với bụng rỗng. | night | {A}:cry"]},
    {"id": "gau-tap-gym", "title": "Gấu trúc đi tập gym", "hook": "Gấu trúc tập gym ngày đầu!",
     "caption": "Ngày đầu đi tập gym, bé gấu trúc hào hứng hết cỡ rồi mệt lả. Bạn đã từng bỏ cuộc sau ngày đầu chưa? Bình luận nhé!",
     "tags": ["#gautruc"], "lines": [
         "{PANDA} quyết tâm giảm cân nên hôm nay đi tập gym lần đầu. | indoor | {PANDA}:jump",
         "{PANDA} nhấc quả tạ lên và rướn người hết sức bình sinh. | indoor | {PANDA}:surprise",
         "Quả tạ nặng quá, {PANDA} ngã lăn ra sàn thở hổn hển. | indoor | {PANDA}:fall",
         "{PANDA} ngồi nghỉ một lát rồi nhìn sang quả táo trên bàn. | indoor | {PANDA}:sit",
         "Cuối buổi, {PANDA} tự thưởng cho mình cả một giỏ táo thật to. | indoor | {PANDA}:laugh"]},
    {"id": "cho-me", "title": "Đi chợ giúp mẹ", "hook": "Mẹ nhờ mua mắm mà quên mất!",
     "caption": "Mẹ dặn mua ba món mà đi chợ về chỉ nhớ có một món. Bạn có hay quên như vậy không? Tag người hay quên nhé!",
     "tags": ["#vuive"], "lines": [
         "Mẹ nhờ {A} ra chợ mua hành, mắm và một mớ rau. | street | {A}:talk",
         "{A} tự tin gật đầu và nói là mình nhớ hết rồi. | street | {A}:point",
         "Đi được nửa đường, {A} dừng lại gãi đầu vì quên mất món đầu tiên. | street | {A}:think",
         "{A} mua đại một túi kẹo vì nghĩ kẹo thì ai cũng thích. | street | {A}:jump",
         "Về đến nhà, mẹ nhìn túi kẹo rồi cười không nói được lời nào. | street | {A}:cry"]},
    # ===================== Đợt 3: 20 truyện mới =====================
    {"id": "wifi-yeu", "title": "Wifi chập chờn", "hook": "Wifi yếu thì phải làm sao?",
     "caption": "Wifi yếu đến mức phải chạy khắp nhà tìm sóng. Bạn từng làm trò gì để có wifi mạnh hơn chưa? Kể mình nghe nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} đang xem phim thì màn hình điện thoại cứ quay vòng mãi. | indoor | {A}:surprise",
         "{A} giơ điện thoại lên cao và đi khắp phòng để tìm sóng. | indoor | {A}:walk",
         "{A} trèo lên ghế, rồi đứng một chân, sóng vẫn chập chờn. | indoor | {A}:jump",
         "Cuối cùng {A} đứng sát cửa sổ, sóng mạnh hẳn lên, thật kỳ lạ. | indoor | {A}:laugh",
         "Hóa ra {B} đứng ngay ngoài cửa sổ, tay cầm cục phát wifi, cười toe. | indoor | {B}:laugh, {A}:surprise | {B}: Mình mượn tí nhé!"]},
    {"id": "an-vung", "title": "Ăn vụng nồi canh", "hook": "Ai ăn vụng nồi canh?",
     "caption": "Ăn vụng mà để lại dấu vết rõ ràng như vậy thì làm sao giấu được. Nhà bạn ai hay ăn vụng nhất? Tag người đó nhé!",
     "tags": ["#gautruc"], "lines": [
         "Mẹ nấu một nồi canh thơm lừng rồi dặn không ai được ăn trước. | indoor | {PANDA}:think",
         "{PANDA} rón rén vào bếp, ngó trước ngó sau thật kỹ. | indoor | {PANDA}:walk",
         "{PANDA} múc một thìa nếm thử, ngon quá liền múc thêm thìa nữa. | indoor | {PANDA}:laugh",
         "Đúng lúc đó {A} bước vào và bắt gặp ngay tại trận. | indoor | {A}:point, {PANDA}:surprise",
         "{PANDA} chối đây đẩy, nhưng mép vẫn còn dính đầy rau. | indoor | {PANDA}:cry, {A}:laugh"]},
    {"id": "tap-bay-diu", "title": "Thả diều trong gió", "hook": "Diều bay hay người bay?",
     "caption": "Thả diều mà suýt bị diều kéo bay theo. Hồi nhỏ bạn có hay thả diều không? Bình luận nhé!",
     "tags": ["#haihuoc"], "lines": [
         "Trời nhiều gió, {A} rủ {B} ra công viên thả diều. | park | {A}:run, {B}:run",
         "{A} chạy thật nhanh, con diều bay vút lên cao. | park | {A}:run, {B}:clap",
         "Gió thổi mạnh quá, con diều kéo {A} chạy theo không dừng được. | park | {A}:run, {B}:surprise",
         "{B} lao tới ôm chặt lấy {A} để giữ lại. | park | {B}:run, {A}:surprise",
         "Cả hai ngã lăn ra cỏ, còn con diều thì bay mất tiêu. | park | {A}:fall, {B}:laugh"]},
    {"id": "nau-com-dien", "title": "Quên bấm nút nồi cơm", "hook": "Cơm đâu? Sao vẫn là gạo?",
     "caption": "Vo gạo, đổ nước đầy đủ, chỉ quên mỗi một nút bấm. Bạn đã từng quên bấm nồi cơm chưa? Thú thật đi nhé!",
     "tags": ["#vuive"], "lines": [
         "Mẹ dặn {A} nấu cơm trước khi cả nhà đi làm về. | indoor | {A}:talk",
         "{A} vo gạo thật sạch, đổ nước đúng vạch rồi đi chơi game. | indoor | {A}:jump",
         "Cả nhà về đến nơi, ai cũng đói meo chờ ăn cơm. | indoor | {B}:sit, {A}:wave",
         "Mở nồi ra mới thấy gạo vẫn còn nguyên, chưa chín chút nào. | indoor | {A}:surprise, {B}:surprise",
         "Hóa ra {A} quên bấm nút, cả nhà đành ăn mì thay cơm. | indoor | {A}:cry, {B}:laugh"]},
    {"id": "meo-ban-phim", "title": "Mèo nằm trên bàn phím", "hook": "Mèo gõ gì vào bài làm?",
     "caption": "Chỉ rời máy tính một phút mà bài làm đã có thêm cả trang chữ lạ. Nhà bạn có bé mèo nào như vậy không? Bình luận nhé!",
     "tags": ["#meocon"], "lines": [
         "{A} đang làm bài trên máy tính thì đứng dậy đi rót nước. | indoor | {A}:walk",
         "{CAT} nhảy ngay lên bàn và nằm dài trên bàn phím ấm áp. | indoor | {CAT}:jump",
         "Quay lại, {A} thấy màn hình đầy những chữ cái lộn xộn. | indoor | {A}:surprise, {CAT}:sit",
         "{A} bế {CAT} ra nhưng bé lại nhảy lên nằm chỗ cũ. | indoor | {A}:talk, {CAT}:jump",
         "Cuối cùng {A} mua cho {CAT} một chiếc gối nhỏ đặt cạnh máy tính. | indoor | {A}:laugh, {CAT}:sit"]},
    {"id": "cun-gac-cong", "title": "Cún canh cửa", "hook": "Cún sủa ai ngoài cửa?",
     "caption": "Cún Vàng canh cửa cực kỳ nghiêm túc, cho đến khi người lạ lấy ra một miếng bánh. Bé cún nhà bạn có dễ bị mua chuộc không? Kể nhé!",
     "tags": ["#chocon"], "lines": [
         "{DOG} được giao nhiệm vụ canh cửa khi cả nhà đi vắng. | street | {DOG}:sit",
         "Có tiếng bước chân, {DOG} đứng bật dậy và sủa vang trời. | street | {DOG}:jump",
         "Người đưa thư lùi lại, rồi lấy ra một miếng bánh thơm phức. | street | {B}:wave, {DOG}:think",
         "{DOG} ngửi ngửi, rồi vẫy đuôi tít mù và nằm lăn ra đất. | street | {DOG}:dance, {B}:laugh",
         "{A} về nhà thì thấy {DOG} đang tiễn người đưa thư như bạn thân. | street | {A}:surprise, {DOG}:laugh"]},
    {"id": "tho-thi-chay", "title": "Thỏ chạy thi lần nữa", "hook": "Thỏ có ngủ quên lần nữa không?",
     "caption": "Thỏ và gấu trúc chạy thi, lần này thỏ có ngủ quên không? Bạn đoán ai thắng? Bình luận nhé!",
     "tags": ["#thocon"], "lines": [
         "{RABBIT} thách {PANDA} chạy thi đến gốc cây cuối công viên. | park | {RABBIT}:point, {PANDA}:surprise",
         "{RABBIT} vọt lên trước, còn {PANDA} lạch bạch chạy theo sau. | park | {RABBIT}:run, {PANDA}:run",
         "Đi được nửa đường, {RABBIT} ngồi nghỉ và thấy buồn ngủ. | park | {RABBIT}:sit",
         "Lần này {RABBIT} tự véo tai mình để không ngủ quên nữa. | park | {RABBIT}:jump, {PANDA}:run",
         "Cả hai về đích cùng lúc, rồi rủ nhau đi ăn cà rốt. | park | {RABBIT}:laugh, {PANDA}:laugh"]},
    {"id": "o-to-bay", "title": "Chiếc ô bay mất giữa trời mưa", "hook": "Chiếc ô bay đi đâu thế?",
     "caption": "Một cơn gió và chiếc ô bay đi mất, ai ngờ lại rơi đúng chỗ cần nó. Bạn có tin vào may mắn không? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "Trời mưa to, {A} che chiếc ô xanh đi trên đường. | rain | {A}:walk",
         "Một cơn gió mạnh thổi qua, cuốn chiếc ô bay vút lên trời. | rain | {A}:surprise",
         "{A} chạy đuổi theo hết sức, sũng nước từ đầu đến chân. | rain | {A}:run",
         "Chiếc ô rơi xuống ngay trước mặt {B}, đang đứng run vì mưa. | rain | {B}:surprise, {A}:run",
         "{A} giơ ô che cho cả hai, dù mình đã sũng nước từ lâu. | rain | {A}:laugh, {B}:laugh"]},
    {"id": "gau-truc-hat", "title": "Gấu trúc hát karaoke", "hook": "Gấu trúc hát karaoke!",
     "caption": "Hát karaoke lạc tông mà vẫn được cả nhóm vỗ tay. Bạn hát karaoke hay hay dở? Thú thật đi nhé!",
     "tags": ["#gautruc"], "lines": [
         "Cả nhóm rủ nhau đi hát karaoke cuối tuần. | indoor | {A}:jump, {B}:clap, {PANDA}:wave",
         "{PANDA} giành micro hát trước, tự tin vô cùng. | indoor | {PANDA}:talk, {A}:idle",
         "Giọng {PANDA} lạc tông đến mức {B} phải bịt tai lại. | indoor | {PANDA}:dance, {B}:cry",
         "Máy chấm điểm hiện lên một con số mười to tướng. | indoor | {PANDA}:surprise, {A}:surprise",
         "Hóa ra máy bị hỏng, nhưng {PANDA} vẫn cúi chào như ngôi sao. | indoor | {PANDA}:laugh, {A}:laugh, {B}:laugh"]},
    {"id": "giam-can", "title": "Giảm cân cùng bạn thân", "hook": "Rủ bạn giảm cân thì sao?",
     "caption": "Hứa cùng nhau giảm cân và cái kết ở quán trà sữa. Bạn có người bạn nào hay rủ ăn như vậy không? Tag vào nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} và {B} hứa với nhau sẽ cùng giảm cân trong tháng này. | park | {A}:point, {B}:clap",
         "Sáng nào hai bạn cũng chạy bộ quanh công viên thật chăm chỉ. | park | {A}:run, {B}:run",
         "Chạy xong, {B} rủ ghé quán uống một ly trà sữa cho đỡ khát. | street | {B}:talk, {A}:think",
         "Một ly thành hai ly, rồi thêm cả bánh ngọt. | park | {A}:laugh, {B}:laugh",
         "Cuối tháng, cả hai bước lên cân và cùng hét lên thất thanh. | park | {A}:surprise, {B}:cry"]},
    {"id": "nhat-duoc-vi", "title": "Nhặt được chiếc ví", "hook": "Nhặt được ví thì làm gì?",
     "caption": "Nhặt được ví và trả lại người mất, phần thưởng thật bất ngờ. Bạn đã từng nhặt được của rơi chưa? Kể mình nghe nhé!",
     "tags": ["#baihoc"], "lines": [
         "{A} đi trên đường thì thấy một chiếc ví nằm dưới đất. | street | {A}:surprise",
         "Mở ra, {A} thấy rất nhiều tiền và một tấm ảnh gia đình. | street | {A}:think",
         "{A} đứng chờ ở đó rất lâu để tìm người đánh rơi. | street | {A}:sit",
         "{B} hớt hải chạy tới, vừa chạy vừa tìm kiếm khắp nơi. | street | {B}:run, {A}:wave",
         "{A} trả lại ví, {B} cảm động mời bạn một tô phở thật to. | street | {B}:laugh, {A}:laugh"]},
    {"id": "meo-so-dua-chuot", "title": "Mèo sợ dưa chuột", "hook": "Mèo sợ gì nhất?",
     "caption": "Mèo Mướp bắt chuột không sợ, chỉ sợ đúng một thứ màu xanh. Bé mèo nhà bạn sợ gì nhất? Bình luận nhé!",
     "tags": ["#meocon"], "lines": [
         "{CAT} đang ăn ngon lành thì thấy một vật màu xanh phía sau. | indoor | {CAT}:sit",
         "{CAT} quay lại và nhảy dựng lên cao như lò xo. | indoor | {CAT}:jump",
         "Hóa ra đó chỉ là một quả dưa chuột {A} để quên. | indoor | {A}:laugh, {CAT}:surprise",
         "{CAT} nằm rạp xuống, mắt nhìn chằm chằm quả dưa chuột không rời. | indoor | {CAT}:sit, {A}:point",
         "{A} cất quả dưa chuột đi, {CAT} liền vênh mặt như chưa từng sợ. | indoor | {CAT}:laugh, {A}:laugh"]},
    {"id": "ngay-mua-dau", "title": "Cơn mưa đầu mùa", "hook": "Mưa đầu mùa thì chơi gì?",
     "caption": "Cơn mưa đầu mùa và những đứa trẻ không chịu vào nhà. Hồi nhỏ bạn có hay tắm mưa không? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "Cơn mưa đầu mùa đổ xuống, mát rượi cả khu phố. | rain | {A}:surprise",
         "{A} chạy ra sân, dang tay đón những giọt mưa đầu tiên. | rain | {A}:dance",
         "{B} và {DOG} cũng lao ra nhảy múa theo. | rain | {B}:dance, {DOG}:jump",
         "Cả nhóm thi nhau nhảy qua những vũng nước nhỏ. | rain | {A}:jump, {B}:jump",
         "Tối đó cả ba cùng hắt xì, nhưng ai cũng cười tít mắt. | rain | {A}:laugh, {B}:laugh, {DOG}:sit"]},
    {"id": "hoc-boi", "title": "Học bơi ngày đầu", "hook": "Học bơi mà sợ nước?",
     "caption": "Ngày đầu học bơi chỉ dám đứng trên bờ. Bạn biết bơi chưa? Ngày đầu học bơi của bạn thế nào? Kể nhé!",
     "tags": ["#haihuoc"], "lines": [
         "Hè này {B} quyết tâm đi học bơi ở bãi biển cùng {A}. | beach | {B}:point, {A}:clap",
         "Đứng trước biển, {B} run cầm cập không dám xuống nước. | beach | {B}:cry, {A}:talk",
         "{A} xuống nước trước để làm mẫu cho bạn xem. | beach | {A}:jump, {B}:idle",
         "Một con sóng nhỏ đánh tới, {A} chới với hét toáng lên. | beach | {A}:surprise, {B}:surprise",
         "Hóa ra nước chỉ sâu đến đầu gối, {B} cười đến mức quên cả sợ. | beach | {B}:laugh, {A}:cry"]},
    {"id": "xay-lau-dai-cat", "title": "Lâu đài cát", "hook": "Lâu đài cát đẹp nhất bãi biển!",
     "caption": "Xây lâu đài cát cả buổi và một con sóng phá tan tất cả. Bạn có thích xây lâu đài cát không? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} và {PANDA} quyết xây lâu đài cát đẹp nhất bãi biển. | beach | {A}:talk, {PANDA}:jump",
         "Hai bạn đắp cát, đào hào cả buổi chiều không nghỉ. | beach | {A}:sit, {PANDA}:sit",
         "Lâu đài vừa xong, ai đi ngang qua cũng dừng lại khen. | beach | {A}:laugh, {PANDA}:clap",
         "Bỗng một con sóng lớn ập vào, cuốn trôi cả lâu đài. | beach | {A}:surprise, {PANDA}:cry",
         "{PANDA} khóc một chút rồi cười nói: mai mình xây cái to hơn! | beach | {PANDA}:laugh, {A}:laugh"]},
    {"id": "chup-anh-tet", "title": "Chụp ảnh sống ảo", "hook": "Chụp một tấm ảnh mất bao lâu?",
     "caption": "Chụp một trăm tấm mà chọn mãi không được tấm nào. Bạn chụp bao nhiêu tấm mới chọn được một tấm ưng ý? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "{B} nhờ {A} chụp giúp một tấm ảnh thật đẹp ở công viên. | park | {B}:talk, {A}:point",
         "{B} tạo dáng đủ kiểu, {A} chụp liền tay cả trăm tấm. | park | {B}:dance, {A}:idle",
         "Xem lại ảnh, tấm nào {B} cũng chê và bắt chụp lại. | park | {B}:cry, {A}:surprise",
         "Trời tối dần, {A} mệt quá ngồi phịch xuống ghế đá. | night | {A}:sit, {B}:talk",
         "Cuối cùng {B} chọn đúng tấm đầu tiên, {A} chỉ biết thở dài. | park | {B}:laugh, {A}:cry"]},
    {"id": "trong-cay", "title": "Trồng cây xanh", "hook": "Cây này bao giờ mới lớn?",
     "caption": "Trồng cây và tưới mỗi ngày, rồi một điều bất ngờ xảy ra. Bạn có trồng cây trong nhà không? Khoe mình nhé!",
     "tags": ["#baihoc"], "lines": [
         "{A} trồng một cây nhỏ trước nhà và hứa ngày nào cũng tưới. | park | {A}:sit",
         "Ngày đầu {A} tưới nước rất chăm, còn nói chuyện với cây. | park | {A}:talk",
         "Sang ngày thứ ba, {A} mải chơi nên quên mất cái cây. | park | {A}:run",
         "{DOG} thấy cây héo liền ngậm bình nước đến tưới giúp. | park | {DOG}:walk, {A}:surprise",
         "Cây xanh tốt trở lại, {A} xấu hổ hứa từ nay không quên nữa. | park | {A}:laugh, {DOG}:jump"]},
    {"id": "may-giat", "title": "Áo trắng thành áo hồng", "hook": "Áo trắng sao thành màu hồng?",
     "caption": "Giặt chung một chiếc tất đỏ và cả tủ áo trắng đổi màu. Bạn từng giặt nhầm như vậy chưa? Thú thật đi nhé!",
     "tags": ["#haihuoc"], "lines": [
         "{A} gom hết quần áo trắng cho vào máy giặt cùng một lúc. | indoor | {A}:talk",
         "Không ai để ý có một chiếc tất đỏ lẫn ở trong. | indoor | {A}:idle",
         "Giặt xong, {A} lấy ra thì toàn bộ áo đã thành màu hồng. | indoor | {A}:surprise",
         "{B} sang chơi, nhìn thấy liền cười ngặt nghẽo. | indoor | {B}:laugh, {A}:cry",
         "Từ hôm đó {A} mặc áo hồng đi học, cả lớp lại khen đẹp. | indoor | {A}:laugh, {B}:clap"]},
    {"id": "thang-may", "title": "Kẹt trong thang máy", "hook": "Thang máy dừng giữa chừng!",
     "caption": "Kẹt thang máy với bạn thân, sợ một chút nhưng vui nhiều chút. Bạn đã từng bị kẹt thang máy chưa? Kể mình nghe nhé!",
     "tags": ["#vuive"], "lines": [
         "{A} và {B} vào thang máy để lên tầng mười. | indoor | {A}:walk, {B}:walk",
         "Đang đi thì thang máy dừng lại, đèn tắt phụt. | indoor | {A}:surprise, {B}:surprise",
         "{B} sợ quá òa khóc, nắm chặt tay {A}. | indoor | {B}:cry, {A}:think",
         "{A} kể chuyện cười để bạn bớt sợ, kể mãi đến hết cả vốn. | indoor | {A}:talk, {B}:laugh",
         "Đèn sáng lại, cửa mở ra, hóa ra hai bạn vẫn đứng ở tầng một. | indoor | {A}:laugh, {B}:laugh"]},
    {"id": "loi-hua-nho", "title": "Lời hứa nhỏ", "hook": "Hứa thì phải giữ lời!",
     "caption": "Một lời hứa nhỏ với bạn thân và cơn mưa không thể ngăn cản. Bạn có hay giữ lời hứa không? Bình luận nhé!",
     "tags": ["#baihoc"], "lines": [
         "Trong nhà, {A} hứa đến công viên lúc năm giờ chơi với {PANDA}. | indoor | {A}:wave",
         "Đến giờ hẹn thì trời đổ mưa thật to. | rain | {A}:surprise",
         "{A} vẫn lấy ô và chạy thật nhanh ra công viên. | rain | {A}:run",
         "Đến nơi, {A} thấy {PANDA} đã đứng chờ sẵn dưới tán cây. | rain | {PANDA}:wave, {A}:surprise",
         "Hai bạn cười vang vì cả hai đều giữ đúng lời hứa. | rain | {A}:laugh, {PANDA}:laugh"]},
    {"id": "bao-ve-bat-trom", "title": "Bác bảo vệ bắt trộm bánh", "hook": "Ai là kẻ trộm bánh?",
     "caption": "Bánh trong căn tin biến mất mỗi đêm, bác bảo vệ quyết tâm bắt cho bằng được. Bạn đoán thủ phạm là ai? Bình luận nhé!",
     "tags": ["#haihuoc"], "lines": [
         "Đêm nào bánh trong căn tin cũng biến mất, {BV} quyết bắt kẻ trộm. | night | {BV}:think",
         "{BV} nấp sau cánh cửa, mắt không dám chớp. | night | {BV}:idle",
         "Bỗng một cái bóng nhỏ rón rén đi vào, đó chính là {MOUSE}. | night | {MOUSE}:walk, {BV}:surprise",
         "{BV} chạy ra túm, nhưng {MOUSE} luồn qua chân bác vèo một cái. | night | {BV}:run, {MOUSE}:run",
         "{BV} thở dốc rồi bật cười, bẻ nửa cái bánh chia cho {MOUSE}. | night | {BV}:laugh, {MOUSE}:jump"]},
    {"id": "co-giao-diem-danh", "title": "Cô giáo điểm danh", "hook": "Điểm danh mà không ai trả lời!",
     "caption": "Cô điểm danh mà không ai trả lời, vì có bạn đang ngủ gật sau đêm thức khuya ôn bài. Bạn có từng ngủ gật vì học khuya không? Kể mình nghe nhé!",
     "tags": ["#hocsinh"], "lines": [
         "Vào lớp, {GV} mở sổ và bắt đầu điểm danh từng bạn. | indoor | {GV}:talk | {GV}: Tí Tếu có mặt chưa?",
         "Không ai trả lời, vì {A} đang ngủ gật trên bàn. | indoor | {A}:sit, {GV}:surprise",
         "{GV} nhẹ nhàng đi tới và gọi to tên bạn ấy. | indoor | {GV}:walk, {A}:sit",
         "{A} giật mình bật dậy hô to: có mặt ạ! Cả lớp cười ầm lên. | indoor | {A}:jump, {GV}:laugh | {A}: Có mặt ạ!",
         "{GV} cười hiền, ôm {A} vì hôm qua bạn thức khuya ôn bài. | indoor | {GV}:clap, {A}:laugh"]},
    {"id": "ong-noi-keo-co", "title": "Ông nội thi kéo co", "hook": "Ông nội mà thắng thì sao?",
     "caption": "Ông nội nhìn hiền vậy thôi nhưng sức khỏe lắm đấy. Nhà bạn có ông bà nào siêu như vậy không?",
     "tags": ["#giadinh"], "lines": [
         "{NOI} rủ {A} và {B} chơi kéo co ngoài công viên. | park | {NOI}:wave, {A}:talk, {B}:talk",
         "Hai bạn nhỏ nghĩ chắc thắng vì ông đã lớn tuổi. | park | {A}:point, {B}:laugh",
         "Trận đấu bắt đầu, {A} và {B} dồn hết sức kéo. | park | {A}:run, {B}:run, {NOI}:idle",
         "{NOI} chỉ nhích nhẹ một cái là hai bạn nhỏ ngã nhào ra đất. | park | {A}:fall, {B}:fall, {NOI}:laugh",
         "Hai bạn ngồi dậy phủi áo rồi xin ông dạy bí quyết. | park | {A}:clap, {B}:clap, {NOI}:talk | {NOI}: Ăn nhiều rau nhé!"]},
    {"id": "cao-lau-ca", "title": "Cáo Láu Cá đổi kẹo lấy bánh", "hook": "Một viên kẹo đổi ba cái bánh?",
     "caption": "Cáo Láu Cá bán kẹo thần đổi ba cái bánh, nhưng kết quả không như Cáo nghĩ. Theo bạn, Cáo có đáng bị trách không? Bình luận nhé!",
     "tags": ["#vuive"], "lines": [
         "{FOX} có một viên kẹo nhỏ và muốn đổi lấy thật nhiều bánh. | street | {FOX}:think",
         "Cáo gặp {B} và nói: đây là kẹo thần, đổi ba cái bánh nhé! | street | {FOX}:talk, {B}:surprise | {FOX}: Đổi ba cái bánh nhé!",
         "{B} tin ngay nên đưa hết bánh cho {FOX}. | street | {B}:wave, {FOX}:jump",
         "Cáo ôm bánh cười khúc khích, còn {B} cắn thử viên kẹo: ngon quá! | street | {FOX}:laugh, {B}:surprise",
         "{B} bẻ đôi viên kẹo mời Cáo, Cáo xấu hổ trả lại hết bánh. | street | {B}:laugh, {FOX}:cry"]},
    {"id": "ho-con-an-vat", "title": "Hổ con ham ăn", "hook": "Hổ con ăn hết cả bàn tiệc!",
     "caption": "Hổ con chỉ định nếm thử một miếng thôi, nhưng mà dừng không được. Bạn có hay như vậy không?",
     "tags": ["#amthuc"], "lines": [
         "{NA} làm một bàn tiệc thật to để mời các bạn đến sinh nhật. | indoor | {NA}:wave",
         "{TIGER} đến sớm nhất và hứa chỉ nếm thử một miếng. | indoor | {TIGER}:walk, {NA}:talk | {TIGER}: Chỉ một miếng thôi!",
         "Một miếng rồi lại thêm một miếng, bàn tiệc cứ vơi dần. | indoor | {TIGER}:dance, {NA}:surprise",
         "Khi các bạn đến thì bàn tiệc đã sạch trơn, {TIGER} ôm bụng ngồi thở. | indoor | {TIGER}:sit, {NA}:cry",
         "{NA} bật cười rồi cả nhóm cùng nhau đi mua bánh mới. | indoor | {NA}:laugh, {TIGER}:laugh"]},
    {"id": "na-thi-chay", "title": "Bé Na thi chạy chậm với Thỏ Bông", "hook": "Thi chạy… xem ai chậm nhất!",
     "caption": "Bé Na dám thi chạy với Thỏ Bông, nhưng luật thi là ai chậm nhất mới thắng. Nếu là bạn, bạn có thắng nổi không? Bình luận nhé!",
     "tags": ["#baihoc"], "lines": [
         "{NA} thách {RABBIT} thi chạy, nhưng ai chậm nhất mới thắng! | park | {NA}:point, {RABBIT}:surprise",
         "{GV} hô bắt đầu, {RABBIT} bước một bước, chân ngứa ngáy lắm rồi. | park | {GV}:talk, {RABBIT}:walk, {NA}:idle",
         "{NA} nhích từng chút một, chậm như một chú ốc sên. | park | {NA}:walk, {RABBIT}:think",
         "{RABBIT} nhịn không nổi, phóng vọt đi, rồi giật mình nhớ ra luật. | park | {RABBIT}:run, {NA}:laugh",
         "{NA} về chót nhưng thắng cuộc, {RABBIT} vỗ tay khen bạn thông minh. | park | {NA}:jump, {RABBIT}:clap"]},
    {"id": "chuot-nhat-an-trom", "title": "Chuột Nhắt và cục pho mát", "hook": "Cục pho mát biến mất đâu rồi?",
     "caption": "Chuột Nhắt Tí cố giấu cục pho mát khỏi mèo, nhưng trốn ở đâu cũng bị phát hiện. Bạn đoán Tí sẽ xử lý thế nào? Bình luận nhé!",
     "tags": ["#meocon"], "lines": [
         "{MOUSE} tìm được một cục pho mát to hơn cả người mình. | indoor | {MOUSE}:jump",
         "Đúng lúc đó {CAT} đi ngang qua và đánh hơi thấy mùi pho mát. | indoor | {CAT}:walk, {MOUSE}:surprise",
         "{MOUSE} hối hả ôm cục pho mát chạy trốn khắp nhà. | indoor | {MOUSE}:run, {CAT}:run",
         "Cuối cùng {MOUSE} dừng lại, bẻ đôi pho mát, chia cho {CAT} một nửa. | indoor | {MOUSE}:talk, {CAT}:surprise | {MOUSE}: Cùng ăn nhé!",
         "Hai bạn ngồi ăn vui vẻ và trở thành bạn thân từ hôm đó. | indoor | {MOUSE}:laugh, {CAT}:laugh"]},
    {"id": "nam-nguoi-ban", "title": "Năm người bạn dựng lều", "hook": "Dựng lều mà quên mang cọc!",
     "caption": "Cả nhóm đi cắm trại nhưng quên mang cọc dựng lều. Cách giải quyết vừa hài vừa dễ thương. Nếu là bạn, bạn sẽ làm gì? Bình luận nhé!",
     "tags": ["#camtrai"], "lines": [
         "{A}, {B} và {FOX} rủ nhau lên núi cắm trại cuối tuần. | winter | {A}:walk, {B}:walk, {FOX}:walk",
         "Đến nơi mới biết cả nhóm quên mang cọc để dựng lều. | winter | {A}:surprise, {B}:cry, {FOX}:think",
         "{FOX} nghĩ ra một ý và bảo mỗi người giữ một góc lều. | winter | {FOX}:talk, {A}:point, {B}:point | {FOX}: Mỗi người một góc!",
         "Gió thổi mạnh làm cả ba bay lên cùng chiếc lều. | winter | {A}:jump, {B}:jump, {FOX}:surprise",
         "Cuối cùng cả nhóm nằm ngắm sao giữa đêm, thấy vui hơn ngủ trong lều. | night | {A}:laugh, {B}:laugh, {FOX}:laugh"]},
]


def _fill(text):
    """Đổi ô giữ chỗ thành tên nhân vật. Từng dòng kịch bản: phần lời kể (trước dấu | đầu tiên) dùng tên gọi ngắn."""
    out = []
    for ln in text.split("\n"):
        head, sep, rest = ln.partition("|")
        if not ln.startswith("#"):
            for k, v in NARR_SHORT.items():
                head = head.replace("{" + k + "}", v)
        ln = head + sep + rest
        for k, v in CAST.items():
            ln = ln.replace("{" + k + "}", v)
        out.append(ln)
    return "\n".join(out)


def script_text(g):
    """Đổi một truyện thành văn bản kịch bản (đúng định dạng của lệnh stickstory --script)."""
    return _fill("# tiêu đề: " + g["title"] + "\n" + "\n".join(g["lines"]))


def pick_gag(history, rnd=None):
    """Chọn truyện chưa đăng gần đây: dùng hết cả thư viện rồi mới quay lại từ đầu."""
    rnd = rnd or random
    recent = set(history[-(len(GAGS) - 2):])
    fresh = [g for g in GAGS if g["id"] not in recent] or GAGS
    return rnd.choice(fresh)
