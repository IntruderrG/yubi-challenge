import os

from bondengine.cli import main, parse_bond

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "data", "sample_bonds.json")


def test_cli_runs_end_to_end_and_reports_bad_bond(capsys):
    assert main([SAMPLE]) == 0
    out = capsys.readouterr().out
    assert "GSEC-2034" in out and "LEAP-MONTHLY" in out
    assert "MATURED-BAD" in out and "ERROR" in out          # rejected with a reason
    assert "NumPy fast path vs exact Decimal path" in out
    assert "Done: 8 priced, 1 rejected" in out


def test_clean_price_input_round_trips(capsys):
    main([SAMPLE])
    line = [l for l in capsys.readouterr().out.splitlines() if l.startswith("CORP-QTR-28")][0]
    assert "99.2500" in line                                  # solved yield reprices to input


def test_parse_bond_roundtrip():
    b = parse_bond({"face": "100", "coupon_rate": "0.05", "issue_date": "2024-01-01",
                    "maturity_date": "2030-01-01", "frequency": 2, "day_count": "30/360"})
    assert b.frequency == 2 and str(b.coupon_rate) == "0.05"