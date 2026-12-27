# Restaurant Ordering Agent — Local WhatsApp-style Simulation

A free, beginner-friendly Python portfolio project demonstrating the conversational logic behind a restaurant ordering chatbot. This is a **rule-based, command-driven local simulation**, not an AI/LLM integration and not a live WhatsApp bot. It uses a fictional restaurant menu and never sends messages, creates real restaurant orders, or processes actual payments.

## What it demonstrates

- Independent in-memory customer sessions
- Takeaway and dine-in ordering, including remembering the dine-in table number
- Menu browsing, item quantities, cart editing and price calculation in PKR
- Order confirmation and a simulated paid/unpaid state
- Automatic cancellation of an unpaid confirmed order if 45 minutes pass
- Basic invalid input handling and state transitions

The 45-minute rule is evaluated when the next message is processed in that session; there is **no background worker**, no real reservation, and no payment processing. The session history is in memory and is lost when the program exits.

## Run locally

Requires Python 3.10 or later. No third-party packages, API keys, or paid services needed.

```bash
python ordering_agent.py
```

For example, enter these commands at the `guest>` prompt:

```text
menu
dine-in
table 3
add 1 2
add 3
cart
confirm
status
pay
status
switch guest2
takeaway
add 2
cart
switch guest
status
quit
```

The first order is PKR 1,120 (two burgers and one portion of fries). `pay` only sets the order's simulated payment status. The second session has its own cart and table memory.

Use `help` for commands. `cancel` cancels a draft or unpaid demo order. After cancellation or simulated payment, `new` starts another order. `remove <item ID> [quantity]` removes items before confirmation.

## Interactive browser demo

Open `index.html` directly in a modern browser (including on a phone) for a standalone graphical version of the rule-based simulation. It needs no Python server and no network access. Use the buttons or the chat input; switch between two fictional guest sessions to see separate carts and table memory. The browser demo checks expiry while the page is open and includes a **Simulate 45 minutes** button to demonstrate unpaid-order cancellation. Like the CLI, it does not connect to the real WhatsApp service or process orders/payments. Session data resets when the page is refreshed.

## Tests

```bash
python -m unittest -v
```

Tests cover session isolation, pricing, quantities, dine-in table memory, confirmation, payment state, cancellation at the 45-minute boundary (with an injected test clock), and resetting a completed order.

## Project structure

- `ordering_agent.py` — conversation state and interactive CLI
- `test_ordering_agent.py` — unit tests using the Python standard library

## Possible future improvements

A real deployment would require an authorized WhatsApp Business API/provider connection, inbound message handling (webhooks), authentication, durable session storage, a real restaurant inventory/order system, a background expiry scheduler, and appropriate permissions, security, and payment integration. None of these services are connected in this project. Any LLM-based natural-language parsing could be added separately after the basic state machine is reliable.
