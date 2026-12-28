"""
historical_gradient_table.py -- co-authored, CC0

Cases placed on one axis, with what happened to each strategy-holder.
Modelled on warnings_branch_table.py: rows by case, a strategy per carrier,
VOID slots kept (never dropped, never read as 0), status tag per row.

AXIS (PROPOSED, operator-stated 2026-11-30):
  POWER_OVER   hold a lead by delaying or denying the other side
  GET_BETTER   hold or gain a lead by own precision / innovation
  MIXED        both moves named in one strategy
  VOID         placement not settled from the record

Status tags: OBSERVED / DERIVED / PROPOSED. Trailing * = thin.
VERIFY = sourcing owed (stated from memory, no source opened in this
session; the egress gate refuses most publisher hosts). VOID = no
information. A thin record leaves the outcome slot VOID.

FRAME NOTE (DERIVED):
  "Delay" carries two senses in these rows and they are kept apart:
    deny     -- slow the other side's capability (export controls)
    buy_time -- a weaker side spends time to blunt a stronger one
                (Thermopylae, Fabian / guerrilla strategy)
  Only `deny` sits on the POWER_OVER end as the operator states the axis.
  `buy_time` is recorded with sense="buy_time" and axis VOID rather than
  forced onto either end. This is the welded-word check (category-weld/)
  applied to the axis's own label.

NOT DONE HERE: no rule is picked, no row is scored against another, and no
outcome is inferred where the record is thin. The outcome scale is
per-row and states its denominator.

stdlib only.
"""

VOID = None

AXIS = ("POWER_OVER", "GET_BETTER", "MIXED", VOID)
OUTCOME = ("HELD", "LOST", "CONTESTED", VOID)   # for the strategy-holder


def strategy(holder, move, axis=VOID, sense=VOID, outcome=VOID,
             outcome_note=VOID, source=VOID, tag=VOID):
    assert axis in AXIS, axis
    assert outcome in OUTCOME, outcome
    return dict(holder=holder, move=move, axis=axis, sense=sense,
                outcome=outcome, outcome_note=outcome_note,
                source=source, tag=tag)


CASES = [
    {
        "case": "US semiconductor export controls vs Chinese AI / chip effort",
        "strategies": [
            strategy("US government (BIS rules, Oct 2022; expanded Oct 2023, Dec 2024)",
                     "restrict export of advanced AI chips and chipmaking tools",
                     axis="POWER_OVER", sense="deny",
                     outcome="CONTESTED",
                     outcome_note="whether the controls delayed Chinese frontier "
                                  "capability, and by how much, is argued both ways; "
                                  "no settled measure",
                     tag="OBSERVED (rules exist); dates VERIFY; outcome DERIVED*"),
            strategy("DeepSeek (V3 Dec 2024, R1 Jan 2025)",
                     "training efficiency on export-compliant hardware "
                     "(H800 per the V3 technical report)",
                     axis="GET_BETTER",
                     outcome="CONTESTED",
                     outcome_note="reported low final-run compute cost is the "
                                  "company's own figure and covers the final run "
                                  "only; total spend not reported",
                     tag="OBSERVED (models released); figures VERIFY"),
            strategy("Huawei with SMIC (Mate 60 Pro, Aug 2023)",
                     "7 nm-class Kirin 9000S made without EUV tools",
                     axis="GET_BETTER",
                     outcome=VOID,
                     outcome_note="yield, volume and cost at that node not "
                                  "established in any source read here",
                     tag="OBSERVED (teardown reports, VERIFY); outcome VOID"),
        ],
    },
    {
        "case": "race framing shedding checks (Minab)",
        "strategies": [
            strategy("named by operator",
                     "race framing used to shed checks",
                     tag="Minab = a place (Hormozgan, Iran); the row refers to an "
                         "event there, named by location on purpose (operator, "
                         "2026-11-30). The event is public; a reader who needs it "
                         "can look it up. Not described here unless a slot needs "
                         "it. Slots stay VOID until a source fills them"),
        ],
    },
    {
        "case": "Thermopylae (480 BCE)",
        "strategies": [
            strategy("Greek allied rearguard (Leonidas)",
                     "hold the pass against a larger Persian army",
                     axis=VOID, sense="buy_time",
                     outcome="LOST",
                     outcome_note="position lost; whether the time bought mattered "
                                  "to Artemisium/Salamis is DERIVED and argued",
                     tag="OBSERVED (Herodotus VII); numbers VERIFY*"),
            strategy("Persian army (Xerxes)",
                     "force the pass; flank by the Anopaea path",
                     axis=VOID,
                     outcome="HELD",
                     outcome_note="tactical win at the pass; campaign later lost",
                     tag="OBSERVED (Herodotus VII); DERIVED*"),
        ],
    },
    {
        "case": "guerrilla / Fabian cases (class)",
        "strategies": [
            strategy("weaker side, indirect strategy",
                     "avoid decisive battle; raise the stronger side's cost over time",
                     axis=VOID, sense="buy_time",
                     outcome=VOID,
                     outcome_note="class row; outcome is case by case, see the "
                                  "two dataset rows below",
                     tag="PROPOSED (row is a class, not a case)"),
        ],
    },
    {
        "case": "Arreguin-Toft, 'How the Weak Win Wars' (International Security, 2001)",
        "strategies": [
            strategy("dataset finding (asymmetric conflicts, c. 1800-1998)",
                     "strategic interaction: weak actors win more often when "
                     "their approach is opposite to the strong actor's "
                     "(direct vs indirect)",
                     axis=VOID,
                     outcome=VOID,
                     outcome_note="per-case outcomes in the dataset; reported "
                                  "trend that the weak win more often over time",
                     source="International Security 26(1), 93-128, 2001, "
                            "doi 10.1162/016228801753212868; book 2005, "
                            "doi 10.1017/CBO9780511521645",
                     tag="OBSERVED (article read in full by a Gemini reader, 2026-12-14; "
                         "N=197 wars listed, 170 with approach coded; its outcome 0 pools "
                         "weak win, stalemate and ongoing)"),
        ],
    },
    {
        "case": "Lyall & Wilson, 'Rage Against the Machines' (International Organization, 2009)",
        "strategies": [
            strategy("dataset finding (counterinsurgencies, c. 1800-2005)",
                     "more mechanized incumbent forces win counterinsurgencies "
                     "less often; mechanism stated as information starvation "
                     "(fewer soldiers among the population)",
                     axis=VOID,
                     outcome=VOID,
                     outcome_note="mechanization raises capability and lowers "
                                  "local information; which end of the axis that "
                                  "is, is not settled here",
                     source="International Organization 63(1), 67-106, 2009, doi 10.1017/S0020818309090031",
                     tag="OBSERVED (article read in full by a Gemini reader, 2026-12-14; "
                         "N=286 insurgencies 1800-2005, 167 after 1917 with the "
                         "mechanization index; outcome has 3 levels)"),
        ],
    },
]


def row_counts(s):
    """Per strategy: which of axis / outcome are filled. VOID counted, not scored."""
    filled = [s["axis"] is not VOID, s["outcome"] is not VOID]
    return sum(filled), filled.count(False)


def tally():
    """Axis x outcome over strategies whose axis AND outcome are both filled.
    Everything else is counted as void, never folded in."""
    t, void = {}, 0
    for c in CASES:
        for s in c["strategies"]:
            if s["axis"] is VOID or s["outcome"] is VOID:
                void += 1
                continue
            t[(s["axis"], s["outcome"])] = t.get((s["axis"], s["outcome"]), 0) + 1
    return t, void


def report():
    for c in CASES:
        print("\n%s" % c["case"])
        for s in c["strategies"]:
            n_f, n_v = row_counts(s)
            print("  - %s: axis %s, sense %s, outcome %s, filled %d void %d  (%s)"
                  % (s["holder"], s["axis"] or "VOID", s["sense"] or "VOID",
                     s["outcome"] or "VOID", n_f, n_v, s["tag"]))
    t, void = tally()
    n = sum(t.values())
    print("\naxis x outcome, both filled: n = %d; void (either slot VOID) = %d" % (n, void))
    for k in sorted(t):
        print("  %-11s %-10s %d" % (k[0], k[1], t[k]))
    print("no rule picked; n is too small and the filled outcomes are mostly CONTESTED.")


def selftest():
    fails = []

    def ok(name, cond):
        print(("PASS  " if cond else "FAIL  ") + name)
        if not cond:
            fails.append(name)
    t, void = tally()
    total = sum(len(c["strategies"]) for c in CASES)
    ok("every strategy is either tallied or counted void", sum(t.values()) + void == total)
    ok("a VOID slot is never read as an outcome",
       all(s["outcome"] in OUTCOME for c in CASES for s in c["strategies"]))
    ok("buy_time rows are not placed on the axis",
       all(s["axis"] is VOID for c in CASES for s in c["strategies"] if s["sense"] == "buy_time"))
    named = [s for c in CASES if c["case"].startswith(("Arreguin", "Lyall"))
             for s in c["strategies"]]
    ok("the two named studies are OBSERVED, with a doi, a sample size and VOID outcomes",
       len(named) == 2 and all(s["tag"].startswith("OBSERVED (article read in full")
                               and "N=" in s["tag"] and "doi 10." in s["source"]
                               and s["outcome"] is VOID and s["axis"] is VOID for s in named))
    ok("the Minab row has every slot VOID",
       all(s[k] is VOID for c in CASES if "Minab" in c["case"] for s in c["strategies"]
           for k in ("axis", "sense", "outcome", "source")))
    try:
        strategy("x", "y", axis="BETTER")
        ok("an axis value outside the set is refused", False)
    except AssertionError:
        ok("an axis value outside the set is refused", True)
    print("checks: 6   failed: %d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    report()
