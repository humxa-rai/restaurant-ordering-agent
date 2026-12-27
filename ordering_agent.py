"""A local, rule-based restaurant conversation simulator (standard library only)."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

# A fictional restaurant menu; all prices are whole Pakistani rupees.
MENU = {
    "1": ("Chicken burger", 450),
    "2": ("Vegetable pizza", 750),
    "3": ("French fries", 220),
    "4": ("Mint lemonade", 180),
}
PAYMENT_WINDOW = timedelta(minutes=45)
HELP = (
    "Commands: menu | takeaway | dine-in | table <1-20> | "
    "add <item ID> [quantity] | remove <item ID> [quantity] | "
    "cart | confirm | pay | status | cancel | new | help"
)


@dataclass
class Session:
    fulfillment: str | None = None
    table: int | None = None
    cart: dict[str, int] = field(default_factory=dict)
    state: str = "draft"
    confirmed_at: datetime | None = None

    @property
    def total(self) -> int:
        return sum(MENU[item][1] * qty for item, qty in self.cart.items())

    def summary(self) -> str:
        lines = ["Cart:"]
        for item, qty in self.cart.items():
            name, price = MENU[item]
            lines.append(f"  {qty} x {name} = PKR {price * qty}")
        if not self.cart:
            lines.append("  (empty)")
        return "\n".join([*lines, f"Total: PKR {self.total}"])


class RestaurantAgent:
    """Keep independent conversations in memory, keyed by a demo session ID."""

    def __init__(self, now=None):
        self.sessions: dict[str, Session] = {}
        self.now = now or (lambda: datetime.now(timezone.utc))

    def session(self, session_id: str) -> Session:
        return self.sessions.setdefault(session_id, Session())

    def receive(self, session_id: str, message: str) -> str:
        """Return the simulated reply; never contacts an external service."""
        session = self.session(session_id)
        expired = self._expire(session)
        words = message.strip().lower().split()
        if not words:
            return "Type help to see the available commands."
        command, args = words[0], words[1:]
        reply = self._handle(session_id, session, command, args)
        if expired:
            return "Demo order automatically cancelled after 45 minutes without simulated payment.\n" + reply
        return reply

    def _expire(self, session: Session) -> bool:
        if (
            session.state == "awaiting_payment"
            and session.confirmed_at is not None
            and self.now() - session.confirmed_at >= PAYMENT_WINDOW
        ):
            session.state = "cancelled"
            return True
        return False

    def _handle(self, session_id: str, s: Session, command: str, args: list[str]) -> str:
        if command == "help":
            return HELP
        if command == "menu":
            return "Fictional menu:\n" + "\n".join(
                f"{item}. {name} — PKR {price}" for item, (name, price) in MENU.items()
            )
        if command == "cart":
            return s.summary()
        if command == "status":
            fulfillment = s.fulfillment or "not selected"
            table = f"; table {s.table}" if s.table is not None else ""
            expiry = ""
            if s.state == "awaiting_payment" and s.confirmed_at is not None:
                remaining = max(0, int((PAYMENT_WINDOW - (self.now() - s.confirmed_at)).total_seconds()))
                expiry = f"; payment window remaining {remaining // 60}m {remaining % 60}s"
            return f"Status: {s.state}; {fulfillment}{table}{expiry}\n{s.summary()}"
        if command == "new":
            if s.state == "awaiting_payment":
                return "Current demo order is awaiting payment. Pay or cancel first."
            if s.state == "draft" and s.cart:
                return "Draft has items. Finish it or cancel before starting another."
            self.sessions[session_id] = Session()
            return "New demo order started. Choose takeaway or dine-in."
        if command == "cancel":
            if s.state == "paid":
                return "A paid demo order cannot be cancelled in this simulation."
            if s.state == "cancelled":
                return "Demo order is already cancelled. Type new to start again."
            s.state = "cancelled"
            return "Demo order cancelled. No real order or money was involved."
        if command == "pay":
            if s.state == "awaiting_payment":
                s.state = "paid"
                return f"SIMULATED payment marked paid: PKR {s.total}. No real money was transferred."
            if s.state == "paid":
                return "This demo order is already marked paid."
            return "No confirmed, unpaid demo order. Type status."
        if command not in {"takeaway", "dine-in", "table", "add", "remove", "confirm"}:
            return "Unknown command. " + HELP
        if s.state != "draft":
            return "This order is locked. Type status, or new after completion/cancellation."
        if command in {"takeaway", "dine-in"} and not args:
            s.fulfillment = command
            s.table = None
            return "Takeaway selected." if command == "takeaway" else "Dine-in selected. Choose table <1-20>."
        if command == "table":
            if s.fulfillment != "dine-in":
                return "Select dine-in before choosing a table."
            if len(args) != 1 or not args[0].isascii() or not args[0].isdigit() or len(args[0]) > 2 or not 1 <= int(args[0]) <= 20:
                return "Choose a valid fictional table: table <1-20>."
            s.table = int(args[0])
            return f"Table {s.table} saved for this demo session."
        if command in {"add", "remove"}:
            if s.fulfillment is None:
                return "Choose takeaway or dine-in first."
            if not args or len(args) > 2 or args[0] not in MENU:
                return "Choose a valid menu item. Example: add 1 2"
            if len(args) == 2 and (not args[1].isascii() or not args[1].isdigit() or len(args[1]) > 2 or not 1 <= int(args[1]) <= 99):
                return "Quantity must be a positive whole number from 1 to 99."
            item = args[0]
            qty = int(args[1]) if len(args) == 2 else 1
            existing = s.cart.get(item, 0)
            if command == "add":
                if existing + qty > 99:
                    return "A menu item can have at most 99 units."
                s.cart[item] = existing + qty
            else:
                if existing < qty:
                    return "Not enough of that item in the cart."
                if existing == qty:
                    del s.cart[item]
                else:
                    s.cart[item] = existing - qty
            return s.summary()
        if command == "confirm" and not args:
            if s.fulfillment is None or not s.cart:
                return "Choose a fulfillment method and add at least one item first."
            if s.fulfillment == "dine-in" and s.table is None:
                return "Please choose your table before confirming."
            s.state = "awaiting_payment"
            s.confirmed_at = self.now()
            return (
                f"Demo order confirmed for PKR {s.total}. Type pay to simulate payment "
                "within 45 minutes. This is not a real restaurant order."
            )
        return "Invalid command syntax. " + HELP


def main() -> None:
    agent = RestaurantAgent()
    current = "guest"
    print("Restaurant ordering agent — LOCAL SIMULATION ONLY.")
    print("No WhatsApp connection, real orders, or real payments.")
    print("Type help. Use switch <demo session ID> to change customer; quit to exit.")
    while True:
        try:
            message = input(f"{current}> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if message.lower() == "quit":
            print("Goodbye.")
            break
        if message.lower().startswith("switch "):
            new_id = message.split(maxsplit=1)[1].strip()
            if not new_id or not all(char.isalnum() or char in "-_" for char in new_id):
                print("Use a simple fictional session ID with letters, numbers, - or _.")
                continue
            current = new_id
            print(f"Now using demo session: {current}")
            continue
        print(agent.receive(current, message))


if __name__ == "__main__":
    main()
