# Data Check Note (v9)

**Prepared by:** Zhikang Xu  
**Access Dates:** 2 December 2026 (OFAC SDN & SFC/HKMA Lists) | 3 December 2026 (SFC Public Register & Multi-Chain Verification Run)

This note records completed, reproducible verification checks on official public files. It introduces no unverified metrics, trading volumes, or market shares.

---

## 1. Official OFAC SDN Field Counts vs. Unique Addresses

OFAC `sdn.csv` truncates remark strings at 1,000 characters, cutting off trailing Digital Currency Addresses. The same-day official `sdn.xml` (`Publish_Date` 12/02/2026, `Record_Count` 19,630) stores each address as an untruncated field. Official duplicate entries are preserved as distinct rows.

| Entity | SDN UID | XML Field Count | Unique Addresses | Breakdown |
|---|---:|---:|---:|---|
| LAZARUS GROUP | 27307 | 8 | 8 | 8 ETH |
| GARANTEX EUROPE OU | 36025 | 12 | 12 | 1 XBT, 7 ETH, 1 USDT, 3 TRX |
| BLENDER.IO | 37070 | 46 | 45 | 46 XBT fields; `3F6bbvS1krsc1qR8FsbTDfYQyvkMm3QvmR` appears twice (UIDs 151501 & 151507) |

- Round 1 parsing of `sdn.csv` yielded truncated counts (Garantex 10, Blender.io 11), confirming why XML ingestion is mandatory for compliance screening pipelines.
- Sources: `https://www.treasury.gov/ofac/downloads/sdn.csv` (`Last-Modified` 14:33:19 GMT) and `https://www.treasury.gov/ofac/downloads/sdn.xml` (`Last-Modified` 14:33:16 GMT). Reproducible via `tools/ofac_field_count.py`.

---

## 2. SFC Formal VATP Licence Dates Grouped by Year

| Licence Year (`dd/mm/yyyy`) | Formally Licensed VATPs | Operators |
|---|---:|---|
| 2020 | 1 | OSL Exchange (`15/12/2020`) |
| 2022 | 1 | HashKey Exchange (`09/11/2022`) |
| 2024 | 5 | HKVAX (`03/10/2024`); HKbitEX, Accumulus, DFX Labs, EX.IO (`18/12/2024`) |
| 2025 | 4 | PantherTrade, YAX (`27/01/2025`); Bullish (`18/02/2025`); BGE (`17/06/2025`) |
| 2026 | 2 | VDX (`13/02/2026`); Bixin.com (`18/05/2026`) |
| **Total** | **13** | Matches SFC licensed-VATP list (updated 16 Oct 2026) |

HKMA's Stablecoins Ordinance (Cap. 656) register (revised 23 Apr 2026) lists 2 licensees effective `10/04/2026`: Anchorpoint (`FRS01`) and HSBC (`FRS02`), out of 36 first-window applications.

---

## 3. Reproducible 67/67 Multi-Chain Cryptographic Address Verification

Running `python3 address_check.py` in `03_公开来源钱包标签与证据包/tools/` verifies all **67** address rows in `csv/07_地址校验结果.csv` with **0 failures**:

- **16 ETH addresses** (1 `HKDAP` official contract + 15 OFAC SDN): Verified via **EIP-55 Keccak-256** (`eth_utils` with pure-Python Keccak-256 fallback). All 16 match their official checksum strings.
- **47 XBT + 1 Omni USDT + 3 TRX addresses (51 non-ETH rows):** Verified via **Base58Check (double-SHA256)** checking P2PKH (`0x00`), P2SH (`0x05`), and TRON mainnet (`0x41`) version bytes.
- **Live On-Chain RPC Contract Probe (`tools/onchain_contract_probe.py`):** Verified Anchorpoint's official `HKDAP` contract (`0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA`) on Ethereum Mainnet at block `26,554,484` (`2026-12-04T04:44:49Z` via `ethereum-rpc.publicnode.com`): confirmed deployed bytecode (`1,945` bytes), ERC-20 name `"HKD At Par"`, symbol `"HKDAP"`, `6` decimals, and live total supply of **`68,104,053.91 HKDAP`** (0 Transfer events in the latest 2,000-block window; archived in `tools/hkdap_live_probe.json`).
