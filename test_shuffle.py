"""Keyboard and replay regressions for the offline five-target illustration."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright


def finish(order, percent):
    # Expand the five moves into a weighted sum, independent of the JS loop.
    targets = dict(zip("ABCDE", [250+28j, 427+132j, 356+318j, 144+318j, 73+132j]))
    step = percent / 100
    keep = 1 - step
    return (250+184j) * keep**5 + step * sum(
        targets[letter] * keep**i for i, letter in enumerate(reversed(order))
    )


class ShuffleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        page = self.page = self.browser.new_page(
            viewport={"width": 360, "height": 800}, reduced_motion="no-preference"
        )
        self.addCleanup(page.close)
        self.errors = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.set_default_timeout(5000)
        # Pause before loading so keyboard input can land mid-animation even on slow CI.
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        page.clock.install(time=start)
        page.clock.pause_at(start + timedelta(seconds=10))
        page.goto(Path(__file__).with_name("index.html").resolve().as_uri())
        page.clock.run_for(1600)
        self.buttons = page.get_by_role("group", name="Your target order").get_by_role("button")
        self.status = page.get_by_role("status").and_(page.locator("#status"))
        self.slider = page.get_by_role("slider")
        self.routes = page.locator("#routes polyline")

    def tearDown(self):
        self.assertFalse(self.errors)

    def check_display(self, order, percent):
        self.assertEqual(self.slider.input_value(), str(percent))
        self.assertEqual(self.page.locator("#current").inner_text(), order)
        self.assertEqual(self.buttons.all_inner_texts(), list(order))
        for i, letter in enumerate(order):
            button = self.buttons.nth(i)
            self.assertEqual(button.get_attribute("aria-label"), f"Position {i+1}, target {letter}")
            self.assertEqual(button.get_attribute("aria-pressed"), "false")
        gap = abs(finish("ABCDE", percent) - finish(order, percent))
        text = f"Finish gap · {gap:.1f} toy units"
        self.assertEqual(self.page.locator("#gap").inner_text(), text)
        self.assertEqual(self.status.inner_text(), f"Your order is {', '.join(order)}. {text}")
        # The readout can be correct while an old frame repaints the SVG.
        self.assertEqual(self.routes.count(), 2)
        for i, sequence in enumerate(("ABCDE", order)):
            points = self.routes.nth(i).get_attribute("points").split()
            self.assertEqual(len(points), 6)
            x, y = map(float, points[-1].split(","))
            self.assertAlmostEqual(complex(x, y), finish(sequence, percent), delta=1e-6)

    def replay_partway(self):
        self.page.get_by_role("button", name="Replay").press("Enter")
        self.page.clock.run_for(400)
        self.assertEqual(self.routes.count(), 2)
        for line in self.routes.all():
            self.assertTrue(2 < len(line.get_attribute("points").split()) < 6)

    def test_keyboard_swap_and_slider_during_replay(self):
        self.check_display("ACEDB", 45)
        self.buttons.first.press("Space")
        self.assertEqual(self.page.get_by_role("button", pressed=True).all_inner_texts(), ["A"])
        self.assertEqual(self.status.inner_text(), "A selected. Pick a second target.")
        self.page.keyboard.press("Tab")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.page.locator(":focus").get_attribute("aria-label"), "Position 2, target A")
        self.page.clock.run_for(1600)
        self.check_display("CAEDB", 45)
        self.replay_partway()
        self.slider.press("ArrowRight")
        self.check_display("CAEDB", 50)
        self.page.clock.run_for(1600)
        self.check_display("CAEDB", 50)

    def test_reset_during_replay(self):
        self.slider.press("End")
        self.buttons.first.press("Enter")
        self.buttons.last.press("Space")
        self.page.clock.run_for(1600)
        self.check_display("BCEDA", 75)
        self.replay_partway()
        self.page.get_by_role("button", name="Reset").press("Space")
        self.page.clock.run_for(1600)
        self.check_display("ACEDB", 45)

        # Interrupt the reset animation too. An uncancelled replay would
        # otherwise finish behind the reset and leave no visible trace.
        self.slider.press("End")
        self.replay_partway()
        self.page.get_by_role("button", name="Reset").press("Enter")
        self.page.clock.run_for(200)
        self.slider.press("ArrowLeft")
        self.page.clock.run_for(1600)
        self.check_display("ACEDB", 40)

    def test_reduced_motion(self):
        self.page.emulate_media(reduced_motion="reduce")
        self.slider.press("Home")
        self.page.get_by_role("button", name="Replay").press("Enter")
        self.check_display("ACEDB", 5)


if __name__ == "__main__":
    unittest.main()
