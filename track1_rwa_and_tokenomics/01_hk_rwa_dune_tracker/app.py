"""Interactive Streamlit Companion Dashboard for Hong Kong RWA Tokenization Tracker."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from scripts.fetch_rwa_metrics import analyze_rwa_metrics, fetch_live_rwa_data, generate_demo_rwa_data

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SQL_DIR = BASE_DIR / "sql"
HKDAP_PROBE_PATH = (
    BASE_DIR.parents[1]
    / "track2_hk_regulatory_v8"
    / "v9"
    / "03_公开来源钱包标签与证据包"
    / "tools"
    / "hkdap_live_probe.json"
)

MINT_BURN_RULES = [
    {
        "事件类型 (Event Type)": "Mint（铸造 / 增发）",
        "evt_Transfer 判定条件": "from == 0x0000...0000 且 to != 0x0000...0000",
        "对 totalSupply() 影响": "+value / 10^decimals（净增加）",
        "典型业务含义": "发行商收到法币/RWA储备后新铸出代币（如 Anchorpoint HKDAP / Ondo 申购）",
    },
    {
        "事件类型 (Event Type)": "Burn（销毁 / 赎回）",
        "evt_Transfer 判定条件": "to == 0x0000...0000 且 from != 0x0000...0000",
        "对 totalSupply() 影响": "-value / 10^decimals（净减少）",
        "典型业务含义": "持有人按合规流程赎回并销毁代币，对应底层资产缩表退出",
    },
    {
        "事件类型 (Event Type)": "Normal Transfer（普通转账 / 归集）",
        "evt_Transfer 判定条件": "from != 0x0000...0000 且 to != 0x0000...0000",
        "对 totalSupply() 影响": "0（总供应量不变）",
        "典型业务含义": "钱包间划转、托管冷热归集、交易所充提、做市调仓（计入大额流向与持仓分布）",
    },
]

RECONCILIATION_LAYERS = [
    {
        "对账层级": "Layer A：链上合约状态直读（Source of Truth）",
        "工具 / 方法": "JSON-RPC 调用 totalSupply() (0x18160ddd) 与 decimals() (0x313ce567)",
        "校验作用": "直接读取当前区块权威总供应量与精度，作为所有 SQL 重算的基准锚点",
        "已知边界 / 偏差来源": "仅依赖单个 RPC 节点最新区块高度；跨链资产需按部署链分别直读再汇总",
    },
    {
        "对账层级": "Layer B1：铸销事件净额累积（DuneSQL 01）",
        "工具 / 方法": "汇总 erc20_ethereum.evt_Transfer 中 0x0 铸造减销毁",
        "校验作用": "还原按日新增铸造量、赎回销毁量与净供应变化曲线",
        "已知边界 / 偏差来源": "若 SQL 限定 >= 2024-01-01，早于 2024 年部署的代币（如 OUSG/CFG/MPL）必须叠加期初余额才能对平",
    },
    {
        "对账层级": "Layer B2：持仓地址余额加总（DuneSQL 02）",
        "工具 / 方法": "按地址聚合 SUM(Received) - SUM(Sent) 并求和",
        "校验作用": "交叉验证 Top-10 集中度与四档持仓分布，核对非零钱包总持仓",
        "已知边界 / 偏差来源": "SQL 过滤 balance > 0.01 粉尘地址，因此聚合总和会略低于合约 totalSupply()",
    },
    {
        "对账层级": "Layer C：协议 TVL 交叉估值（DefiLlama）",
        "工具 / 方法": "DefiLlama API 拉取协议级 TVL 与链上 totalSupply * price 对比",
        "校验作用": "辅助验证协议整体规模量级与长期增长趋势是否一致",
        "已知边界 / 偏差来源": "DefiLlama 统计跨链与协议锁仓，而单链 ERC-20 口径受 NAV 延迟/治理代币排除影响，不能替代 Layer A",
    },
]

UNCONFIRMABLE_ADDRESS_ROLES = [
    {
        "无法确认的地址类别": "1. 无公开标签的普通 EOA 地址",
        "链上可观测特征": "仅可见地址哈希、余额及与代币合约的 Transfer 记录",
        "为什么无法确认真实用途": "03_stablecoin_hk_flow_monitor.sql 仅匹配 Dune labels.addresses；未上榜地址统一标为 Unlabeled Peer，无法凭转账区分高净值个人、OTC 或做市商",
        "本看板处理规范": "保留原地址与金额统计，严禁主观猜测实体归属",
    },
    {
        "无法确认的地址类别": "2. 未披露官方地址清单的 HK 持牌 / 申请中 VATP",
        "链上可观测特征": "疑似大额充提模式或社区零散传闻标签",
        "为什么无法确认真实用途": "SFC 官网仅公示持牌主体（13 家 VATP）而非完整热/冷/归集地址表；未获官方披露的地址无法证实",
        "本看板处理规范": "在 03 SQL 注释中明确排除未证实 VATP，仅跟踪公开标签实体",
    },
    {
        "无法确认的地址类别": "3. 未声明用途的多签与托管金库合约",
        "链上可观测特征": "Safe / Proxy / Vault 合约字节码与签名阈值",
        "为什么无法确认真实用途": "没有发行商公告、审计报告或链上签名证明时，无法区分自有财库、客户隔离冷钱包还是做市库存",
        "本看板处理规范": "统一标记为“合约托管/金库待核验”，不归入单一商业用途",
    },
    {
        "无法确认的地址类别": "4. 私有链 / 联盟链内部账本（如 FRS02 / Project Ensemble）",
        "链上可观测特征": "公链无公开区块浏览器或 RPC 端点",
        "为什么无法确认真实用途": "permissioned DLT 不对外暴露内部账户与转账流水，外部完全无法读取或审计",
        "本看板处理规范": "明确区分公链可验证范围（如 FRS01 HKDAP ETH 主网）与私有链黑箱边界",
    },
    {
        "无法确认的地址类别": "5. 交易所内部账本划转与跨链桥/聚合器中继",
        "链上可观测特征": "仅出现中继合约（Bridge / Router / Relayer）或内部热钱包互转",
        "为什么无法确认真实用途": "CEX 内部撮合不上链；中继合约仅反映路由路径，无法仅凭单笔 Transfer 穿透识别最终受益人（UBO）",
        "本看板处理规范": "仅记录合约级交互特征，不穿透推断线下业务属性",
    },
]

st.set_page_config(
    page_title="HK RWA Tokenization Tracker",
    page_icon="🏛️",
    layout="wide",
)


@st.cache_data(ttl=1800)
def load_cached_or_demo(use_demo: bool, days: int) -> tuple[pd.DataFrame, bool]:
    """Load cached/live CSV or synthetic demo timeseries."""
    if use_demo:
        return generate_demo_rwa_data(days=days), True
    csv_path = DATA_DIR / "rwa_tvl_timeseries.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        kpi_path = DATA_DIR / "rwa_kpis.json"
        is_demo = False
        if kpi_path.exists():
            is_demo = json.loads(kpi_path.read_text(encoding="utf-8")).get("data_mode") == "DEMO_SYNTHETIC"
        return df, is_demo
    return generate_demo_rwa_data(days=days), True


def load_hkdap_probe() -> dict[str, Any]:
    """Load the latest JSON-RPC live probe snapshot for HKDAP if present."""
    if HKDAP_PROBE_PATH.exists():
        return json.loads(HKDAP_PROBE_PATH.read_text(encoding="utf-8"))
    return {}


def render_overview_page(filtered_df: pd.DataFrame, result: Any) -> None:
    """Render Page 1: Protocol TVL metrics, charts, and DuneSQL suite."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Tracked RWA TVL", f"${result.kpis['total_tracked_tvl_usd'] / 1e9:,.2f}B")
    col2.metric("Tracked Protocols", str(result.kpis["tracked_protocols"]))
    col3.metric("Treasury Vertical Share", f"{result.kpis['tokenized_treasuries_share_pct']:.1f}%")
    col4.metric("Leading Protocol", f"{result.kpis['top_protocol']} ({result.kpis['top_protocol_share_pct']:.1f}%)")

    st.subheader("Protocol TVL Over Time (USD)")
    pivot = filtered_df.pivot_table(index="date", columns="protocol", values="tvl_usd", aggfunc="last").ffill().fillna(0)
    st.area_chart(pivot)

    st.subheader("Protocol Breakdown & Growth Metrics")
    st.dataframe(result.summary_table, use_container_width=True)

    st.subheader("Included DuneSQL Queries")
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    if sql_files:
        selected_sql = st.selectbox("Inspect DuneSQL Query", [p.name for p in sql_files])
        st.code((SQL_DIR / selected_sql).read_text(encoding="utf-8"), language="sql")


def render_data_verification_page(result: Any, hkdap_probe: dict[str, Any]) -> None:
    """Render Page 2: On-chain event classification, supply reconciliation, and attribution limits."""
    st.header("🔍 数据核对与审计边界 (Data Verification & Reconciliation)")
    st.caption(
        "面向面试追问与合规审计的方法论说明：基于 DuneSQL 01–03 查询、DefiLlama API 与以太坊 JSON-RPC 实测探针口径。"
    )

    st.subheader("1. 如何区分铸造 / 销毁（Mint / Burn）与普通转账（Normal Transfer）")
    st.dataframe(pd.DataFrame(MINT_BURN_RULES), use_container_width=True, hide_index=True)
    st.warning(
        "**三大常见误判边界：**\n"
        "1. **`0x000...dEaD` 黑洞地址或锁仓合约不属于合约层 Burn：** 链上仍触发非零目标 `Transfer`，`totalSupply()` 并不会减少，只在流通量口径区分。\n"
        "2. **Rebasing 生息代币（如 `rUSDY`）：** 每日派息通过内部份额乘数调整余额，不会为每个持有人逐笔 emit `Transfer(0x0 -> holder)`，不能仅靠历史 Transfer 累加还原当前余额。\n"
        "3. **Proxy 代理与白名单暂停合约：** 升级逻辑或紧急冻结可能影响事件解码，必须配合合约状态直读交叉验证。"
    )

    st.subheader("2. 如何对账供应量（3-Layer Supply Reconciliation）")
    supply_val = hkdap_probe.get("total_supply_tokens")
    block_val = hkdap_probe.get("latest_block")
    decimals_val = hkdap_probe.get("erc20_decimals")
    bytecode_val = hkdap_probe.get("bytecode_bytes")
    window_info = hkdap_probe.get("transfer_activity_in_window", {})

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "HKDAP 合约直读总供应量",
        f"{supply_val:,.2f} HKDAP" if isinstance(supply_val, (int, float)) else "N/A",
        help="来源：Ethereum Mainnet JSON-RPC totalSupply() 直读（非近似估算）",
    )
    m2.metric("探针核验区块高度", f"#{block_val:,}" if isinstance(block_val, int) else "N/A")
    m3.metric(
        "精度 / 字节码长度",
        f"{decimals_val} dec · {bytecode_val} B" if decimals_val is not None else "N/A",
    )
    m4.metric(
        "近 2,000 区块事件数",
        f"M:{window_info.get('mint_events', 0)} / B:{window_info.get('burn_events', 0)} / P2P:{window_info.get('p2p_transfer_events', 0)}",
    )

    st.dataframe(pd.DataFrame(RECONCILIATION_LAYERS), use_container_width=True, hide_index=True)
    st.info(
        f"**标准对账排错顺序：** (1) 核查起始日期截断（`01` 号 SQL 自 `2024-01-01` 起算）→ "
        f"(2) 核对 `tokens.erc20` 精度读取（例如 `HKDAP` 为 `6` 位、`OUSG` 为 `18` 位）→ "
        f"(3) 检查 Rebasing/跨链桥逻辑 → (4) 对比协议级 DefiLlama TVL"
        f"（当前看板追踪总 TVL：`${result.kpis['total_tracked_tvl_usd'] / 1e9:,.2f}B`，"
        f"Top 协议：`{result.kpis['top_protocol']}`）与单链代币市值的统计口径差异。"
    )

    st.subheader("3. 哪些地址用途无法仅凭链上数据确认")
    st.dataframe(pd.DataFrame(UNCONFIRMABLE_ADDRESS_ROLES), use_container_width=True, hide_index=True)

    with st.expander("查看核心核对 SQL 口径与实测 JSON 证据"):
        st.markdown("**A. `01_rwa_token_supply_tvl.sql` 零地址铸销识别逻辑**")
        st.code(
            "SUM(CASE\n"
            '  WHEN t."from" = 0x0000000000000000000000000000000000000000 THEN CAST(t.value AS DOUBLE) / POWER(10, r.decimals)\n'
            '  WHEN t."to"   = 0x0000000000000000000000000000000000000000 THEN -CAST(t.value AS DOUBLE) / POWER(10, r.decimals)\n'
            "  ELSE 0\n"
            "END) AS net_supply_change",
            language="sql",
        )
        if hkdap_probe:
            st.markdown("**B. `hkdap_live_probe.json` 以太坊主网实测快照**")
            st.json(hkdap_probe)


st.title("🏛️ Hong Kong RWA Tokenization Tracker")
st.caption(
    "Companion Python/Streamlit explorer paired with DuneSQL queries for tracking "
    "institutional RWA protocols (Ondo, Centrifuge, Maple, OpenEden, Backed)."
)

with st.sidebar:
    st.header("Navigation / 页面导航")
    page = st.radio(
        "选择视图",
        options=["1. RWA TVL & DuneSQL", "2. Data Verification / 数据核对"],
        index=0,
    )
    st.divider()
    st.header("Data Controls")
    mode = st.radio(
        "Data Source",
        options=["Cached / Live DefiLlama", "Demo Synthetic Mode"],
        index=0,
    )
    lookback = st.slider("Lookback Window (Days)", min_value=30, max_value=365, value=180, step=30)
    refresh_live = st.button("Fetch Live DefiLlama Data")

if refresh_live:
    try:
        raw_df = fetch_live_rwa_data(days=lookback)
        is_demo_flag = False
        st.success("Fetched live protocol TVL from DefiLlama API.")
    except Exception as exc:
        st.warning(f"Live API fetch failed ({exc}). Falling back to synthetic demo data.")
        raw_df = generate_demo_rwa_data(days=lookback)
        is_demo_flag = True
else:
    raw_df, is_demo_flag = load_cached_or_demo(mode == "Demo Synthetic Mode", lookback)

raw_df["date"] = pd.to_datetime(raw_df["date"])
cutoff = raw_df["date"].max() - pd.Timedelta(days=lookback)
filtered_df = raw_df[raw_df["date"] >= cutoff].copy()

result = analyze_rwa_metrics(filtered_df, is_demo=is_demo_flag)

if result.is_demo:
    st.info("Currently displaying **synthetic demo data**. Click **Fetch Live DefiLlama Data** in the sidebar when online.")

if page.startswith("1."):
    render_overview_page(filtered_df, result)
else:
    render_data_verification_page(result, load_hkdap_probe())
