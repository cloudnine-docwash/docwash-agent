# Docwash — Dark-Bid Formatting-Trap Checker Agent

An AI checker that catches hidden formatting traps in bid documents before submission.

## Problem

In blind-review ("dark bid") tendering, bids are judged with bidder identity hidden, and strict formatting rules apply. A stray header, a wrong font, or an identifying mark can void an otherwise winning bid. Small teams check these rules by eye, under deadline, and still miss traps.

## Solution

Docwash is a Fetch.ai uAgents agent implementing the Agent Chat Protocol, designed to be registered on Agentverse and used directly inside ASI:One. Paste bid text into the chat and Docwash scans it for the traps that void bids under anonymous-review rules:

- Bidder-identifying marks (company name fields, legal representative, licence/tax numbers)
- Contact details (phone numbers, email addresses)
- Seal/signature traces
- Logo, watermark, header/footer markers
- Inconsistent font or size declarations

It returns a fix list to clear before the deadline. The checker is deterministic — no LLM API key required.

## Run locally

```bash
pip install -r requirements.txt
python agent.py
```

The agent starts locally and prints its address. To use it in ASI:One, register it on [Agentverse](https://agentverse.ai) (hosted or mailbox agent) so it becomes discoverable in ASI:One chat.

## Test the checker without the agent runtime

```bash
python -c "from agent import check_bid_text; print(check_bid_text(open('sample.txt').read()))"
```

`sample.txt` is a synthetic, desensitized excerpt containing deliberate traps (bidder name field, phone number, seal mention, mixed fonts). Expected output: a fix list flagging each trap category.

## Notes

- Text pre-check covers identity exposure and declared font/size conflicts. Layout items (margins, line spacing, page-number position, paper and binding) still need checking against the tender document in the original file.
- Built for Merry Shipmas (Fetch.ai "Get your agent hired" main challenge; Nebius + Shelled AI power-ups), targeting small bidding teams in China who lose tenders over invisible document rules.
