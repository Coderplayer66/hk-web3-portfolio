"""Unit tests for the address-check tools multi-chain address check & RPC probe tools."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

from address_check import classify_eth, to_eip55, verify_non_eth  # noqa: E402
from onchain_contract_probe import run_self_test  # noqa: E402


class TestAddressTools(unittest.TestCase):
    def test_eip55_matches_hkdap_and_ofac(self) -> None:
        hkdap = "0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA"
        self.assertEqual(to_eip55(hkdap.lower()), hkdap)
        res = classify_eth(hkdap)
        self.assertTrue(res["valid"])
        self.assertTrue(res["checksum_ok"])

        bad = hkdap.lower()
        res_bad = classify_eth(bad)
        self.assertTrue(res_bad["valid"])
        self.assertFalse(res_bad["checksum_ok"])

    def test_base58check_btc_trx_usdt(self) -> None:
        btc = verify_non_eth("XBT", "3Lpoy53K625zVeE47ZasiG5jGkAxJ27kh1")
        self.assertTrue(btc["valid"] and btc["checksum_ok"])

        trx = verify_non_eth("TRX", "TFwjPScaJRCbSWVAywE1S1WgaUgSnyYUbD")
        self.assertTrue(trx["valid"] and trx["checksum_ok"])

        corrupted_trx = verify_non_eth("TRX", "TFwjPScaJRCbSWVAywE1S1WgaUgSnyYUbX")
        self.assertFalse(corrupted_trx["valid"])

    def test_onchain_probe_abi_self_test(self) -> None:
        out = run_self_test()
        self.assertEqual(out["self_test"], "PASS")


if __name__ == "__main__":
    unittest.main()
