"""Docwash — dark-bid (anonymous review) formatting-trap checker agent.

Merry Shipmas / Fetch.ai "Get your agent hired" entry.
Runs as a uAgents agent implementing the Agent Chat Protocol so it can be
registered on Agentverse and used directly inside ASI:One.

The checker itself is deterministic (no LLM key needed): it scans pasted bid
text for the traps that void bids under anonymous-review rules — bidder
identifying marks, contact details, seals/signatures, inconsistent font or
size declarations — and returns a fix list. That is the actual task execution
the challenge asks for, not a chat wrapper.

NOTE: uAgents / chat-protocol imports follow the current Fetch.ai docs
pattern; verify against the installed uagents version before deploying.
"""

import os
import re
import uuid
from datetime import datetime, timezone

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

agent = Agent(name="docwash", seed=os.environ.get("DOCWASH_AGENT_SEED"))
chat_proto = Protocol(spec=chat_protocol_spec)

# --- deterministic checker -------------------------------------------------

IDENTITY_PATTERNS = [
    (r"公司名称|投标人名称|单位名称|企业名称", "投标人名称字段"),
    (r"法定代表人|法人代表", "法定代表人信息"),
    (r"联系人|联系电话|联系方式|手机|座机", "联系方式"),
    (r"1[3-9]\d{9}", "疑似手机号码"),
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "疑似邮箱地址"),
    (r"公章|盖章|签字|签名|印章", "签章痕迹"),
    (r"营业执照|统一社会信用代码|税号", "证照/税号信息"),
    (r"logo|标志|商标|水印|页眉|页脚", "logo/水印/页眉页脚标记"),
    (r"有限公司|集团|研究院|设计院", "疑似单位名称"),
]
FONT_RE = re.compile(r"(宋体|仿宋|楷体|黑体|微软雅黑|Times New Roman|Arial)")
SIZE_RE = re.compile(r"(小?[一二三四五六七八九十]号|小?\d+(?:\.\d+)?\s*(?:pt|磅))")


def check_bid_text(text: str) -> str:
    findings = []
    for pattern, label in IDENTITY_PATTERNS:
        hits = re.findall(pattern, text, flags=re.IGNORECASE)
        if hits:
            findings.append(f"- 身份暴露风险「{label}」：出现 {len(hits)} 处（如「{hits[0]}」）")
    fonts = sorted(set(FONT_RE.findall(text)))
    if len(fonts) > 1:
        findings.append(f"- 字体声明不一致：文中出现 {', '.join(fonts)}，暗标通常要求全册统一字体")
    sizes = sorted(set(SIZE_RE.findall(text)))
    if len(sizes) > 2:
        findings.append(f"- 字号声明过多：{', '.join(sizes)}，核对是否与招标文件暗标格式要求一致")
    if not findings:
        return (
            "Docwash 预检完成：粘贴文本中未发现身份暴露标记或字体/字号声明冲突。\n"
            "提醒：页边距、行距、页码位置、纸张与装订等版式项需在原文档中按招标文件逐项核对，"
            "文本预检覆盖不了这一层。"
        )
    return (
        "Docwash 预检完成，发现以下暗标排雷项（提交前逐项清除/核对）：\n"
        + "\n".join(findings)
        + "\n提醒：页边距、行距、页码位置等版式项还需在原文档中按招标文件核对。"
    )


# --- chat protocol wiring ---------------------------------------------------

def _reply(text: str) -> ChatMessage:
    return ChatMessage(
        timestamp=datetime.now(timezone.utc),
        msg_id=uuid.uuid4(),
        content=[TextContent(type="text", text=text)],
    )


@chat_proto.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    text = "".join(
        item.text for item in msg.content if isinstance(item, TextContent)
    ).strip()
    if len(text) < 20:
        await ctx.send(sender, _reply(
            "我是 Docwash，暗标标书排雷 agent。把标书正文（或其中一段）粘贴发给我，"
            "我会检查身份暴露标记、签章痕迹、字体/字号声明冲突，并给出提交前修复清单。"
        ))
        return
    await ctx.send(sender, _reply(check_bid_text(text)))


@chat_proto.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info(f"ack from {sender}: {msg.acknowledged_msg_id}")


agent.include(chat_proto, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
