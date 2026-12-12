# 数据核对说明（v9）

**编制人：** 徐志康  
**访问日期：** 2026年12月2日（OFAC SDN 与 SFC/HKMA 名单）｜ 2026年12月3日（证监会公众纪录册与多链地址全校验复现）

本页只记录已经完成且有公开官方出处的核对与可复现脚本验证，不新增未核实的交易量或市场份额。

## 1. 官方 OFAC SDN「字段条数」与「不重复地址」
- `sdn.csv` 备注栏截断于 1,000 字符；同一期 `sdn.xml`（`Publish_Date` 12/02/2026，`Record_Count` 19630）保留完整独立字段。
- 三实体字段数 / 不重复地址数：LAZARUS GROUP `8/8`、GARANTEX EUROPE OU `12/12`、BLENDER.IO `46/45`（`3F6bbvS1krsc1qR8FsbTDfYQyvkMm3QvmR` 出现两次，UID 151501 与 151507）。可用 `tools/ofac_field_count.py` 复现。

## 2. 证监会 13 家正式持牌 VATP 发牌年份分布
- `2020`: 1（OSL）；`2022`: 1（HashKey）；`2024`: 5（HKVAX, HKbitEX, Accumulus, DFX Labs, EX.IO）；`2025`: 4（PantherTrade, YAX, Bullish, BGE）；`2026`: 2（VDX, Bixin.com）。合计 **13** 家。
- 金管局 Cap. 656 稳定币持牌人：**2** 家（`FRS01` Anchorpoint、`FRS02` 汇丰，2026-04-10 生效；`36` 为首批申请数）。

## 3. 67/67 全量多链地址密码学校验复现
在 `03_公开来源钱包标签与证据包/tools/` 运行 `python3 address_check.py`，对 `csv/07_地址校验结果.csv` 全表 **67 条**地址全部校验通过（`failures=0`）：
- **16 条 ETH**：EIP-55 Keccak-256 校验通过（1 条 HKDAP 官方合约 + 15 条 OFAC）。
- **47 条 XBT + 1 条 Omni USDT + 3 条 TRX**：Base58Check 双 SHA-256 及版本字节（`0x00`/`0x05`/`0x41`）校验全部通过。
- **链上合约实测 (`onchain_contract_probe.py` / `hkdap_live_probe.json`)**：于 `2026-12-04T04:44:49Z` 通过 `ethereum-rpc.publicnode.com` 在以太坊主网区块 `26,554,484` 实测 Anchorpoint 官方 `HKDAP` 合约（`0x87622385F960fcCB3121d6D0A9513bd1D9Bed6cA`）：确认为已部署合约（`1,945` 字节）、ERC-20 名称 `"HKD At Par"`、符号 `"HKDAP"`、精度 `6` 位小数、链上总供给 **`68,104,053.91 HKDAP`**（近 2,000 区块内 0 笔转账）。
