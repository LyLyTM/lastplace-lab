"""Exact finite model of last-place memory with a prepaid loss account.

Self-formalised from the abstract of arXiv:2612.41406 (abstract only).
All probabilities and values are exact Fractions.  Units: one solved
issue = +1, one wrong patch that passes the tests = -HARM, one extra
attempt (retry or memory) costs COST.  Net value is measured against
stopping after the no-memory attempts have all failed.
"""
from fractions import Fraction
from itertools import product

F = Fraction
COST = F(1, 10)
HARM = F(1)
WORST = COST + HARM          # worst-case net loss of one memory attempt
SOLVE = F(1) - COST          # net value of a correct passing patch
REJECT = -COST               # net value of a patch the tests reject
WRONG = -(HARM + COST)       # net value of a wrong patch that passes


def memory_outcomes(pi, s_good=F(4, 5), f_bad=F(1, 5)):
    """Outcome distribution of one last-place memory attempt.

    pi = P(record is good).  A good record produces a correct patch
    that passes with prob. s_good; a bad record produces a wrong patch
    that passes with prob. f_bad; otherwise the tests reject it.
    Returns dict value -> probability (exact).
    """
    out = {}
    for val, p in ((SOLVE, pi * s_good),
                   (WRONG, (1 - pi) * f_bad),
                   (REJECT, pi * (1 - s_good) + (1 - pi) * (1 - f_bad))):
        out[val] = out.get(val, F(0)) + p
    return out


def retry_outcomes(r=F(3, 10), f_retry=F(0)):
    """One more no-memory retry: solves w.p. r, wrong-passes w.p. f_retry."""
    out = {}
    for val, p in ((SOLVE, r), (WRONG, f_retry), (REJECT, 1 - r - f_retry)):
        if p:
            out[val] = out.get(val, F(0)) + p
    return out


def expected(dist):
    return sum(v * p for v, p in dist.items())


def threshold_pi(target, s_good=F(4, 5), f_bad=F(1, 5)):
    """Exact pi where E[memory] = target (linear in pi)."""
    e0 = expected(memory_outcomes(F(0), s_good, f_bad))
    e1 = expected(memory_outcomes(F(1), s_good, f_bad))
    return (target - e0) / (e1 - e0)


# ---------------------------------------------------------------- streams
# State: (balance_units, pending) where money is in tenths and pending is
# a tuple of reserved-but-unassessed actual net values (tenths), oldest
# first.  An attempt needs balance >= WORST (11 tenths) free; the reserve
# is deducted at attempt time and settled at assessment: balance +=
# WORST + actual_value (so a gain raises the balance above the start).

def _settle(balance, pending, delay):
    """Assess entries older than `delay` issues.  Pending entries carry
    their age implicitly by position: caller appends one slot per issue.
    Here pending is a tuple of (value_tenths, age)."""
    keep = []
    for val, age in pending:
        if age >= delay:
            balance += 11 + val
        else:
            keep.append((val, age))
    return balance, tuple(keep)


def stream_dp(n, pi, budget, delay=0, policy="lastplace",
              s_good=F(4, 5), f_bad=F(1, 5), r=F(3, 10),
              assess_error=F(0)):
    """Exact DP over a stream of n already-failed issues.

    budget in whole units (Fraction); delay = issues until assessment
    (delay >= n means never assessed inside the stream).
    policy: 'lastplace' (memory attempt iff reserve fits), 'unbounded'
    (always memory), 'retry' (always retry), 'stop'.
    assess_error: prob. a wrong-passing patch is assessed as harmless
    (refund as if rejected) -- breaks the guarantee.
    Returns dict with expected total net value, expected attempts,
    prob. an attempt was ever blocked, worst-case total net loss over
    the support, and P(total net loss > budget).
    """
    mem = memory_outcomes(pi, s_good, f_bad)
    ret = retry_outcomes(r)
    start_bal = int(budget * 10)
    # state -> (prob, exp_value_so_far_weighted, exp_attempts_weighted,
    #           blocked_prob_weighted) ; value tracked via distribution
    # of (state, total_value_tenths) for worst-case / exceedance.
    dist = {((start_bal, ()), 0, False): F(1)}   # (state,total,blocked)
    exp_attempts = F(0)
    for _ in range(n):
        new = {}
        for ((bal, pending), total, blocked), p in dist.items():
            bal, pending = _settle(bal, pending, delay)
            aged = tuple((v, a + 1) for v, a in pending)
            if policy == "stop":
                key = ((bal, aged), total, blocked)
                new[key] = new.get(key, F(0)) + p
                continue
            if policy == "retry":
                for val, q in ret.items():
                    key = ((bal, aged), total + int(val * 10), blocked)
                    new[key] = new.get(key, F(0)) + p * q
                exp_attempts += p
                continue
            # memory policies
            can = policy == "unbounded" or bal >= 11
            if not can:
                key = ((bal, aged), total, True)
                new[key] = new.get(key, F(0)) + p
                continue
            exp_attempts += p
            for val, q in mem.items():
                vt = int(val * 10)
                # assessment may misread a wrong pass as a rejection
                readings = [(vt, F(1))]
                if val == WRONG and assess_error:
                    readings = [(vt, 1 - assess_error),
                                (int(REJECT * 10), assess_error)]
                for read_vt, rq in readings:
                    if policy == "unbounded":
                        nb, np_ = bal, aged
                    else:
                        nb = bal - 11
                        np_ = aged + ((read_vt, 0),)
                    key = ((nb, np_), total + vt, blocked)
                    new[key] = new.get(key, F(0)) + p * q * rq
        dist = new
    exp_val = sum(F(total, 10) * p for (_, total, _), p in dist.items())
    worst_loss = max(-F(total, 10) for (_, total, _) in dist)
    p_blocked = sum(p for (_, _, b), p in dist.items() if b)
    p_exceed = sum(p for (_, total, _), p in dist.items()
                   if -F(total, 10) > budget)
    return {"expected": exp_val, "attempts": exp_attempts,
            "p_blocked": p_blocked, "worst_loss": worst_loss,
            "p_exceed": p_exceed}


def worst_case_loss(n, budget, delay=0):
    """Adversarial census: every memory attempt wrong-passes.
    Returns (attempts_made, total_net_loss) under the account rule."""
    bal = int(budget * 10)
    pending = []
    attempts = 0
    loss = F(0)
    for _ in range(n):
        keep = []
        for val, age in pending:
            if age >= delay:
                bal += 11 + val
            else:
                keep.append((val, age + 1))
        pending = keep
        if bal >= 11:
            bal -= 11
            pending.append((-11, 0))
            attempts += 1
            loss += WORST
    return attempts, loss


# ------------------------------------------------------------- memory-first
def memory_first(pi, a_solve=F(1, 2), s_good=F(4, 5), f_bad=F(1, 5),
                 r=F(3, 10)):
    """One issue, three placements of the record.  The agent alone
    solves w.p. a_solve; if it fails, a retry solves w.p. r.
    - 'first': record attempt first; a wrong pass is kept and blocks
      the agent entirely; a rejection falls back to agent+retry.
    - 'last': agent, then retry, then record only if both failed.
    - 'never': agent+retry only.
    Value = solved(+1) / wrong-kept(-HARM) / nothing(0), minus COST
    per extra attempt (retry / record).  Exact expectations.
    """
    mem = memory_outcomes(pi, s_good, f_bad)
    p_solve_mem = mem.get(SOLVE, F(0))
    p_wrong_mem = mem.get(WRONG, F(0))
    p_rej_mem = mem.get(REJECT, F(0))
    agent = a_solve + (1 - a_solve) * (r - COST)   # agent then retry
    never = agent
    first = (p_solve_mem * 1 + p_wrong_mem * (-HARM)
             + p_rej_mem * agent - COST)
    reach = (1 - a_solve) * (1 - r)                # both failed
    last = agent + reach * expected(mem)
    return {"first": first, "last": last, "never": never,
            "reach_last": reach}


# ------------------------------------------------------------------- oracle
def oracle_vs_both(pi, r=F(3, 10), s_good=F(4, 5), f_bad=F(1, 5)):
    """Per failed issue: oracle picks the better of {retry, memory}
    knowing both outcomes; 'both' retries first and uses the record
    only if the retry did not solve (paying both costs when needed).
    Joint outcomes independent.  Exact expectations and the gap."""
    mem = memory_outcomes(pi, s_good, f_bad)
    ret = retry_outcomes(r)
    e_oracle = e_both = F(0)
    for (rv, rp), (mv, mp) in product(ret.items(), mem.items()):
        p = rp * mp
        e_oracle += p * max(rv, mv)
        e_both += p * (rv if rv == SOLVE else rv + mv)
    return {"oracle": e_oracle, "both": e_both, "gap": e_oracle - e_both}


# --------------------------------------------------------- selection / bias
def conditional_pi(types, attempts):
    """Difficulty types: list of (prior, fail_prob_per_attempt,
    pi_record_good).  After `attempts` no-memory failures, Bayes gives
    the record quality mix among issues reaching last place."""
    weights = [(prior * fail ** attempts, pi) for prior, fail, pi in types]
    total = sum(w for w, _ in weights)
    return sum(w * pi for w, pi in weights) / total, total


# ------------------------------------------------- heterogeneous allocation
def allocation_dp(items, budget_units):
    """items: list of (expected_value, reserve_units) in stream order.
    Optimal subset under a hard reserve budget (knapsack, exact) vs
    first-come-first-served.  Returns (optimal, first_come, chosen)."""
    best = {0: (F(0), ())}
    for i, (val, res) in enumerate(items):
        for used, (tot, chosen) in list(best.items()):
            nu = used + res
            if nu <= budget_units and (nu not in best
                                       or tot + val > best[nu][0]):
                best[nu] = (tot + val, chosen + (i,))
    opt_val, opt_chosen = max(best.values())
    fc_val, fc_used = F(0), 0
    for val, res in items:
        if fc_used + res <= budget_units:
            fc_used += res
            fc_val += val
    return opt_val, fc_val, opt_chosen
