"""10 exact tables for the last-place memory model.  Run:
python3 -m benchmarks.bench"""
from fractions import Fraction as F

from lastplace.core import (
    COST, WORST, allocation_dp, conditional_pi, expected, memory_first,
    memory_outcomes, oracle_vs_both, retry_outcomes, stream_dp,
    threshold_pi, worst_case_loss,
)


def show(title, rows):
    print(f"\n== {title} ==")
    for row in rows:
        print("  " + row)


def main():
    show("1. E[last-place attempt] theo pi (retry E=0.20, stop=0)",
         [f"pi={float(pi):.2f}  E={float(expected(memory_outcomes(pi))):+.3f}"
          for pi in (F(0), F(1, 4), F(3, 10), F(1, 2), F(3, 4), F(1))]
         + [f"nguong hoa von vs stop pi={threshold_pi(F(0))}, "
            f"vs retry pi={threshold_pi(expected(retry_outcomes()))}"])

    show("2. Test cho qua sai f_bad day nguong hoa von",
         [f"f={float(f):.2f}  E(pi=0)={float(expected(memory_outcomes(F(0), f_bad=f))):+.3f}"
          f"  pi*={float(threshold_pi(F(0), f_bad=f)):.4f}"
          for f in (F(0), F(1, 20), F(1, 5), F(1, 2), F(1))])

    show("3. Vi tri dat ban ghi (1 issue, agent tu giai 1/2, retry 3/10)",
         [f"pi={float(pi):.2f}  first={float(d['first']):.4f} "
          f"last={float(d['last']):.4f} never={float(d['never']):.4f}"
          for pi in (F(1, 4), F(1, 2), F(3, 4))
          for d in (memory_first(pi),)])

    rows = []
    for pi in (F(1, 4), F(1, 2), F(3, 4)):
        for budget in (F(1), F(11, 10), F(2), F(5), F(100)):
            d = stream_dp(20, pi, budget, delay=3)
            rows.append(f"pi={float(pi):.2f} B={float(budget):6.1f} "
                        f"E={float(d['expected']):+.3f} "
                        f"attempts={float(d['attempts']):5.2f} "
                        f"P(block)={float(d['p_blocked']):.3f} "
                        f"worst_loss={float(d['worst_loss']):.1f}")
    show("4. Dong 20 issue, delay tham dinh 3, theo ngan sach B", rows)

    show("5. Delay tham dinh bop thong luong (pi=1/2, B=5, n=20)",
         [f"delay={delay:2d}  E={float(d['expected']):+.3f} "
          f"attempts={float(d['attempts']):5.2f} "
          f"P(block)={float(d['p_blocked']):.3f}"
          for delay in (0, 1, 3, 5, 20)
          for d in (stream_dp(20, F(1, 2), F(5), delay=delay),)])

    show("6. Census doi khang: moi luot deu sai-qua-test (n=20)",
         [f"B={float(b):.1f} delay={delay:2d}  attempts={a} "
          f"loss={float(loss):.1f} (khong ngan sach: 22.0)"
          for b, delay in ((F(1), 0), (F(11, 10), 0), (F(5), 0),
                           (F(5), 3), (F(5), 20))
          for a, loss in (worst_case_loss(20, b, delay=delay),)])

    show("7. Oracle chon retry/memory vs lam ca hai (tuan tu)",
         [f"f={float(f):.2f} pi={float(pi):.2f}  "
          f"oracle={float(d['oracle']):.4f} both={float(d['both']):.4f} "
          f"gap={float(d['gap']):.4f} (cost={float(COST)})"
          for f in (F(0), F(1, 20), F(1, 5))
          for pi in (F(1, 4), F(1, 2), F(3, 4))
          for d in (oracle_vs_both(pi, f_bad=f),)])

    types = [(F(1, 2), F(1, 5), F(4, 5)), (F(1, 2), F(4, 5), F(1, 5))]
    show("8. Lech chon loc: issue song sot toi last-place kho hon",
         [f"attempts_truoc={a}  P(toi last)={float(reach):.4f} "
          f"pi|toi={float(cpi):.4f} "
          f"E={float(expected(memory_outcomes(cpi))):+.4f}"
          for a in range(5)
          for cpi, reach in (conditional_pi(types, a),)])

    show("9. Tham dinh sai pha vo bao dam (pi=1/4, B=5, n=20, delay=0)",
         [f"assess_error={float(e):.1f}  worst_loss={float(d['worst_loss']):.1f} "
          f"P(loss>B)={float(d['p_exceed']):.4f} E={float(d['expected']):+.3f}"
          for e in (F(0), F(1, 10), F(1, 2), F(1))
          for d in (stream_dp(20, F(1, 4), F(5), delay=0,
                              assess_error=e),)])

    items = ([(expected(memory_outcomes(F(1, 4))), 11)] * 10
             + [(expected(memory_outcomes(F(3, 4))), 11)] * 10)
    opt, fc, chosen = allocation_dp(items, 55)
    show("10. Phan bo ngan sach di the: 10 issue pi=1/4 truoc, 10 pi=3/4 sau",
         [f"reserve/attempt={float(WORST)}, B=5.5 (5 luot)",
          f"first-come E={float(fc):+.3f}  optimal E={float(opt):+.3f} "
          f"chosen={chosen}",
          "first-come dot ngan sach vao ban ghi xau truoc khi ban tot toi"])


if __name__ == "__main__":
    main()
