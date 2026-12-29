# instrument-index — gaps

Status: label only, co-authored (Claude Opus 5.5 with JinnZ2), 2026-11-30. Nothing here is repaired.

    GAP_ID          INX-01-COVERAGE-SELFTEST-ABSENT
    DOMAIN          instrument-index / test coverage
    STATE           unowned
    KIND            internal
    WHAT_EXISTS     coverage.py answers --selftest by redirecting to
                    test_index.py beside it (coverage.py main(), ~line 166).
                    tests/test_build_index.py covers build_index.py and the
                    coverage declaration template, not coverage.py itself.
    WHAT_IS_MISSING test_index.py has never been committed at any path:
                    instrument-index/, repo root, or archive/instrument-index/
                    (GitHub commits API returns none for all three). So
                    coverage.py's select/declare paths carry no test, and the
                    redirect points at a file that does not exist.
                    KNOWN_RED 16.2 item 2 records it as parked, awaiting JinnZ2.
    ENTRY_POINT     either write test_index.py against coverage.py as it is, or
                    change the redirect to name what does exist. STATE.md notes
                    coverage.py will break when the delivered module lands
                    (read_header / collect / axis_check, no BuildRefused), so a
                    test written now would pin the reconstruction, not the
                    delivered module.
    NOTE            NATIVE, raised by voice channel 2026-11-30; found while
                    repairing KNOWN_RED rule (d) on this branch.
