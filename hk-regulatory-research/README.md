# Hong Kong Virtual Asset Regulatory Research

**Author:** Zhikang Xu (徐志康)

This section presents research on Hong Kong's virtual asset regulatory landscape, built entirely from public sources. It maps the licensed virtual asset trading platform (VATP) ecosystem, summarizes recent regulatory developments, and documents a reproducible data-verification workflow for public wallet and contract data.

## Contents

### Reports

The `reports/` folder contains three PDF briefs:

- [`01_HK_Virtual_Asset_Ecosystem_Brief.pdf`](reports/01_HK_Virtual_Asset_Ecosystem_Brief.pdf) — overview of Hong Kong's licensed virtual asset ecosystem
- [`02_HK_Regulatory_BiWeekly_Digest.pdf`](reports/02_HK_Regulatory_BiWeekly_Digest.pdf) — digest of recent Hong Kong virtual asset regulatory developments
- [`03_Data_Verification_Note.pdf`](reports/03_Data_Verification_Note.pdf) — note on the data sources and verification methods used

### Research modules

- `01_香港虚拟资产公开生态图/` — Hong Kong virtual asset public ecosystem map: licensed VATP and stablecoin snapshot charts, and deposit/withdrawal verification templates for core licensed platforms.
- `02_香港虚拟资产监管公开动态摘要/` — summaries of public regulatory developments, including biweekly digests and a commercial-impact comparison across licensed VATPs, independent custodians, local OTC desks, and banks / stored value facility (SVF) licensees.
- `03_公开来源钱包标签与证据包/` — public-source wallet labels and evidence pack, with Python tools for multi-chain address validation (`tools/address_check.py`, covering EIP-55, Base58Check and related checks) and Ethereum contract probing over JSON-RPC (`tools/onchain_contract_probe.py`), plus offline tests.

## Sources

Research is based on public materials from official and primary sources, including:

- Securities and Futures Commission (SFC) public register of licensed virtual asset trading platforms
- Hong Kong Monetary Authority (HKMA) materials on the Faster Payment System (FPS) and stored value facilities
- Hong Kong Interbank Clearing Limited (HKICL) FPS documentation
- Hong Kong Legislative Council bills and gazettes (info.gov.hk)
- Anchorpoint Financial public FAQs
- U.S. Office of Foreign Assets Control (OFAC) SDN list

## Open-source credits

- [eth-utils](https://github.com/ethereum/eth-utils) (MIT License) — Ethereum address utility functions; license text included in the tools folder
- [openpyxl](https://openpyxl.readthedocs.io/) — Excel workbook generation
- [ReportLab](https://www.reportlab.com/) — PDF generation

## Notes

All information comes from public sources and is provided for research purposes only. It is not legal, regulatory, or investment advice. Regulatory status can change; readers should verify current information with the relevant authorities.
