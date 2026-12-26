# lastplace-lab

Mô hình hữu hạn **chính xác** (số hữu tỉ `Fraction`, thư viện chuẩn thuần)
của quy tắc "bộ nhớ ở vị trí cuối" (last-place memory) với tài khoản
tổn thất trả trước, tự hình thức hoá từ abstract của bài
[Memory in the Last Place: Stored Records for Coding Agents with a Bounded Net Loss](https://arxiv.org/abs/2612.41406)
(Mehmet Iscan, arXiv:2612.41406, nộp 24/12/2026).

> Chỉ đọc abstract. Số liệu MBPP+/HumanEvalFix, lãi ròng 0,461 và ngân
> sách 5 giữ tổn thất tối đa 4,0 so 30,8 của bài báo **không** được tái
> lập ở đây. Mọi con số dưới đây là của mô hình nhỏ tự định nghĩa
> trong repo này.

## Mô hình

- Đơn vị: giải được một issue = $+1$, patch sai mà test cho qua
  (wrong-pass) = $-1$ (hại), mỗi lượt thử thêm (retry hoặc bản ghi)
  tốn chi phí $1/10$. Giá trị ròng đo so với dừng lại sau khi mọi lượt
  không-bộ-nhớ đã trượt.
- Một lượt bản ghi ở vị trí cuối: bản ghi tốt với xác suất $\pi$, khi
  đó patch đúng qua test với xác suất $4/5$; bản ghi xấu ($1-\pi$)
  patch sai qua test với xác suất $f=1/5$; còn lại test bác bỏ.
  Retry không bộ nhớ giải được với xác suất $3/10$.
- Tài khoản tổn thất trả trước: ngân sách $B$; mỗi lượt bản ghi phải
  ký quỹ tổn thất xấu nhất $11/10$ (chi phí + hại) từ số dư khả dụng,
  ký quỹ giữ tới khi thẩm định sau `delay` issue mới quyết toán theo
  tổn thất thật (lãi làm số dư tăng trên mức ban đầu). Không đủ ký quỹ
  thì không thử. DP exact trên dòng issue theo (số dư, hàng đợi ký
  quỹ chưa thẩm định, tổng giá trị), census đối kháng, so sánh vị trí
  đặt bản ghi (đầu/cuối/không), oracle chọn retry/bản ghi, lệch chọn
  lọc theo độ khó, thẩm định sai, phân bổ ngân sách dị thể.

Chạy: `python3 -m unittest discover -s tests` (18 test) và
`python3 -m benchmarks.bench` (10 bảng, ~13 giây).

## Phát hiện chính

1. **Ngưỡng chất lượng bản ghi là một điểm, không phải một vùng**:
   $E[\text{bản ghi}] = \pi - 3/10$ exact, nên hoà vốn so với dừng tại
   $\pi=3/10$ và chỉ thắng một retry nữa ($E=1/5$) khi $\pi>1/2$.
   Bản ghi "tốt một nửa" ($\pi=1/2$) ngang retry, không hơn.
2. **Test cho qua sai là thứ đẩy ngưỡng**: $f=0$ thì $\pi^*=1/8$,
   $f=1/5$ thì $3/10$, $f=1/2$ thì $6/13\approx0{,}46$, $f=1$ thì
   $11/18\approx0{,}61$. Hại không nằm ở bản ghi xấu mà ở xác suất
   test không bắt được nó.
3. **Vị trí cuối đổi dấu kết luận ở cùng một bản ghi**: một issue,
   agent tự giải $1/2$, retry $3/10$ — $\pi=1/2$: đặt đầu $0{,}500$
   (thua không dùng $0{,}600$, vì wrong-pass chặn mất lượt agent),
   đặt cuối $0{,}670$ (thắng). Đặt đầu chỉ thắng không-dùng khi
   $\pi>21/32\approx0{,}66$; đặt cuối thắng ngay $\pi>3/10$ trên phần issue
   tới được vị trí cuối ($35\%$). Đây là cơ chế "không bao giờ thay
   patch đã qua test" của abstract, đo được.
4. **Ngân sách chặn tổn thất xấu nhất exact, nhưng có hạt ký quỹ**:
   dòng 20 issue, mọi $\pi$, mọi delay: tổn thất xấu nhất $\le B$
   exact ($P(\text{loss}>B)=0$), không ngân sách là $22$. Nhưng
   $B<11/10$ thì **không bao giờ thử được lượt nào** ($B=1$ cho
   $E=0$ kể cả $\pi=3/4$) — ngân sách dưới một ký quỹ là ngân sách
   chết. Census đối kháng mọi lượt đều wrong-pass với $B=5$ chỉ dùng
   4 lượt, tổn thất $4{,}4$ (hạt $11/10$ lãng phí $0{,}6$), trong khi
   hỗn hợp outcome có bác bỏ $-1/10$ chạm đúng trần $5{,}0$.
5. **Ngân sách không biến bản ghi xấu thành tốt, nó chỉ cắt đuôi**:
   $\pi=1/4$ ($E=-0{,}05$/lượt): $B=5$, delay 3 cho $E=-0{,}827$ trên
   20 issue so $-1{,}000$ không ngân sách — vẫn âm, chỉ là âm có trần.
   Ngược lại $\pi=3/4$: $B=11/10$ đã lấy $2{,}599/9{,}000$ của mức
   không trần nhờ lãi nạp lại tài khoản (5,78 lượt từ một ký quỹ).
6. **Delay thẩm định bóp thông lượng theo $\lfloor B/(11/10)\rfloor$
   mỗi cửa sổ**: $\pi=1/2$, $B=5$, $n=20$: delay $0\to E=3{,}985$,
   $3\to3{,}826$ ($P(\text{bị chặn})=0{,}317$), $5\to3{,}094$,
   không thẩm định trong dòng $\to$ đúng 4 lượt, $E=0{,}800$. Ngân
   sách danh nghĩa 5 mà thẩm định chậm thì hiệu dụng chỉ là 4 ký quỹ
   quay vòng chậm.
7. **Oracle chỉ hơn "làm cả hai" tối đa một chi phí — trừ khi test
   sai**: $f=0$: gap oracle so retry-rồi-bản-ghi là $0{,}070<$
   chi phí $0{,}1$ mọi $\pi$ (khớp khẳng định abstract "apart from
   test errors"). $f=1/5$: gap $0{,}175$ tại $\pi=1/4$ — phần vượt
   chi phí chính là hại wrong-pass mà oracle né được còn "làm cả
   hai" phải chịu.
8. **Lệch chọn lọc ăn mòn $\pi$ ở vị trí cuối**: hai loại độ khó
   (dễ: trượt $1/5$/lượt, $\pi=4/5$; khó: trượt $4/5$, $\pi=1/5$,
   prior đều): $\pi$ vô điều kiện $1/2$ ($E=+0{,}20$) tụt còn $0{,}32$
   sau 1 lượt trượt và $0{,}235$ sau 2 lượt — **dưới ngưỡng hoà vốn
   $3/10$**, $E=-0{,}065$. Càng bắt agent thử nhiều lượt trước, phần
   issue còn lại càng là phần bản ghi cũng kém; đo $\pi$ trên toàn bộ
   issue sẽ đánh giá quá cao lượt cuối.
9. **Thẩm định sai phá vỡ bảo đảm ngay ở xác suất nhỏ**: thẩm định
   nhầm wrong-pass thành bác bỏ với xác suất $1/10$ ($\pi=1/4$,
   $B=5$): tổn thất xấu nhất nhảy $5{,}0\to22{,}0$,
   $P(\text{loss}>B)=1{,}85\%$. Bảo đảm "mọi dòng chạy" của abstract
   đứng trên giả định thẩm định đúng — sai một mắt xích là mất tính
   "mọi", chỉ còn tính xác suất.
10. **First-come đốt ngân sách vào bản ghi xấu đến trước**: 10 issue
    $\pi=1/4$ rồi 10 issue $\pi=3/4$, $B=5{,}5$ (5 ký quỹ): đến-trước-
    thử-trước $E=-0{,}250$, phân bổ tối ưu (để dành cho $\pi=3/4$)
    $E=+2{,}250$. Tài khoản chung không tự biết issue nào đáng ký quỹ;
    thứ tự dòng quyết định ai ăn ngân sách.

## Giới hạn

Chỉ đọc abstract; không tái lập MBPP+/HumanEvalFix, mô hình ngôn ngữ,
bản ghi thật hay chứng minh gốc. Xác suất/hại/chi phí là tham số tự
định nghĩa; issue độc lập, một bản ghi mỗi issue, hại bị chặn ở 1,
thẩm định đúng trừ bảng 9. Hướng tiếp: đọc toàn văn đối chiếu cơ chế
tài khoản gốc, hại/chi phí dị thể theo issue, bản ghi dùng lại nhiều
issue (tương quan phá giả định độc lập), chính sách giữ ký quỹ theo
$\pi$ ước lượng, retry cũng có wrong-pass.

## English summary

Exact finite model (rational arithmetic, standard library only) of
last-place memory with a prepaid loss account, self-formalised from
the abstract of arXiv:2612.41406 (abstract only; the paper's
MBPP+/HumanEvalFix numbers are not reproduced). Findings: record
quality break-even is a point ($\pi=3/10$ vs stopping, $1/2$ vs one
more retry); test false-passes move that threshold most; last-place
placement flips the sign versus memory-first at the same $\pi$; the
budget caps worst-case loss exactly but budgets below one reserve
($11/10$) never attempt anything; assessment delay throttles
throughput to $\lfloor B/(11/10)\rfloor$ reserves per window; the
oracle gap stays within one attempt cost only without test errors;
selection bias pushes conditional record quality below break-even
after two failed attempts; assessment errors break the every-run
guarantee; first-come spending wastes the shared budget on early bad
records.
