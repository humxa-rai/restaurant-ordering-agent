import unittest
from datetime import datetime, timedelta, timezone

from ordering_agent import RestaurantAgent


class RestaurantAgentTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.agent = RestaurantAgent(now=lambda: self.now)

    def send(self, message, session="demo"):
        return self.agent.receive(session, message)

    def confirmed(self):
        self.send("takeaway")
        self.send("add 1 2")
        self.send("confirm")

    def test_menu(self):
        self.assertIn("Chicken burger", self.send("menu"))
        self.assertIn("PKR 450", self.send("menu"))

    def test_mode_required(self):
        self.assertIn("Choose takeaway", self.send("add 1"))

    def test_cart_price_and_remove(self):
        self.send("takeaway")
        self.send("add 1 2")
        self.send("add 3 1")
        self.assertIn("PKR 1120", self.send("cart"))
        self.assertIn("PKR 670", self.send("remove 1"))
        self.assertIn("Not enough", self.send("remove 1 2"))

    def test_quantity_validation(self):
        self.send("takeaway")
        self.assertIn("Quantity", self.send("add 1 0"))
        self.assertIn("Quantity", self.send("add 1 -2"))
        self.assertIn("Quantity", self.send("add 1 101"))
        self.assertIn("Quantity", self.send("add 1 ²"))
        self.assertIn("valid menu", self.send("add 9"))
        self.assertEqual(0, self.agent.session("demo").total)

    def test_dine_in_requires_valid_table(self):
        self.send("dine-in")
        self.send("add 2")
        self.assertIn("choose your table", self.send("confirm"))
        self.assertIn("valid fictional", self.send("table 21"))
        self.assertIn("Table 3", self.send("table 3"))
        self.assertIn("confirmed", self.send("confirm"))
        self.assertIn("table 3", self.send("status"))

    def test_takeaway_clears_table(self):
        self.send("dine-in")
        self.send("table 5")
        self.send("takeaway")
        self.assertIsNone(self.agent.session("demo").table)

    def test_payment_not_before_confirmation(self):
        self.assertIn("No confirmed", self.send("pay"))

    def test_confirmation_payment_and_lock(self):
        self.confirmed()
        self.assertIn("locked", self.send("add 2"))
        self.assertIn("awaiting_payment", self.send("status"))
        self.assertIn("SIMULATED payment", self.send("pay"))
        self.assertIn("already marked paid", self.send("pay"))
        self.assertIn("cannot be cancelled", self.send("cancel"))

    def test_expiry_boundary(self):
        self.confirmed()
        self.now += timedelta(minutes=44, seconds=59)
        self.assertIn("awaiting_payment", self.send("status"))
        self.now += timedelta(seconds=1)
        result = self.send("pay")
        self.assertIn("automatically cancelled", result)
        self.assertIn("No confirmed", result)
        self.assertEqual("cancelled", self.agent.session("demo").state)

    def test_paid_order_does_not_expire(self):
        self.confirmed()
        self.send("pay")
        self.now += timedelta(hours=1)
        self.assertIn("Status: paid", self.send("status"))

    def test_session_isolation(self):
        self.send("dine-in", "a")
        self.send("table 2", "a")
        self.send("add 3 2", "a")
        self.send("takeaway", "b")
        self.send("add 2", "b")
        self.assertIn("PKR 440", self.send("cart", "a"))
        self.assertIn("PKR 750", self.send("cart", "b"))
        self.assertIn("table 2", self.send("status", "a"))
        self.assertNotIn("table 2", self.send("status", "b"))

    def test_new_after_cancellation(self):
        self.confirmed()
        self.assertIn("awaiting payment", self.send("new"))
        self.assertIn("cancelled", self.send("cancel"))
        self.assertIn("New demo", self.send("new"))
        self.assertEqual(0, self.agent.session("demo").total)
        self.assertEqual("draft", self.agent.session("demo").state)


if __name__ == "__main__":
    unittest.main()
