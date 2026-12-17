from typing import List
from unittest.mock import Mock

from evdev import InputEvent, ecodes, KeyEvent

from barcode_server.keyevent_reader import KeyEventReader
from tests import TestBase


class KeyEventReaderTest(TestBase):

    @staticmethod
    def fake_input_loop(input: List[InputEvent]):
        input_events = input

        def read_loop():
            for event in input_events:
                yield event

        return read_loop

    @staticmethod
    def mock_input_event(keycode, keystate) -> InputEvent:
        input_event = Mock(spec=InputEvent)
        input_event.type = 1
        input_event.keystate = keystate  # 0: UP, 1: Down, 2: Hold
        input_event.keycode = keycode
        # inverse lookup of the event code in the target structure
        code = next(key for key, value in ecodes.keys.items() if value == keycode)
        input_event.code = code

        return input_event

    def generate_input_event_sequence(self, expected: str, finish_line: bool = True) -> List[InputEvent]:
        events = []
        keycodes = list(map(lambda x: self.character_to_keycode(x), expected))

        for item in keycodes:
            for keystate in [KeyEvent.key_down, KeyEvent.key_up]:
                event = self.mock_input_event(keycode=item, keystate=keystate)
                events.append(event)

        if finish_line:
            for keystate in [KeyEvent.key_down, KeyEvent.key_up]:
                event = self.mock_input_event(keycode="KEY_ENTER", keystate=keystate)
                events.append(event)

        return events

    @staticmethod
    def character_to_keycode(character: str) -> str:
        char_to_keycode_map = {
            '0': "KEY_KP0",
            '1': "KEY_KP1",
            '2': "KEY_KP2",
            '3': "KEY_KP3",
            '4': "KEY_KP4",
            '5': "KEY_KP5",
            '6': "KEY_KP6",
            '7': "KEY_KP7",
            '8': "KEY_KP8",
            '9': "KEY_KP9",

            '*': "KEY_KPASTERISK",
            '/': "KEY_SLASH",
            '-': "KEY_KPMINUS",
            '+': "KEY_KPPLUS",
            '.': "KEY_DOT",
            ',': "KEY_COMMA",
            '?': "KEY_QUESTION",

            '\n': "KEY_ENTER",
        }
        return char_to_keycode_map[character]

    def test_mock_gen(self):
        # GIVEN
        expected = [
            self.mock_input_event(keycode="KEY_KPMINUS", keystate=KeyEvent.key_down),
            self.mock_input_event(keycode="KEY_KPMINUS", keystate=KeyEvent.key_up),

            self.mock_input_event(keycode="KEY_DOT", keystate=KeyEvent.key_down),
            self.mock_input_event(keycode="KEY_DOT", keystate=KeyEvent.key_up),

            self.mock_input_event(keycode="KEY_KPMINUS", keystate=KeyEvent.key_down),
            self.mock_input_event(keycode="KEY_KPMINUS", keystate=KeyEvent.key_up),

            self.mock_input_event(keycode="KEY_ENTER", keystate=KeyEvent.key_down),
            self.mock_input_event(keycode="KEY_ENTER", keystate=KeyEvent.key_up),
        ]
        text = "-.-"

        # WHEN
        input_events = self.generate_input_event_sequence(text)

        # THEN
        self.assertEqual(len(expected), len(input_events))
        for i in range(0, len(expected)):
            self.assertEqual(expected[i].keycode, input_events[i].keycode)

    async def test_numbers(self):
        # GIVEN
        under_test = KeyEventReader()
        expected = "0123456789"
        input_events = self.generate_input_event_sequence(expected)
        input_device = Mock()
        input_device.read_loop = self.fake_input_loop(input_events)

        # WHEN
        line = under_test.read_line(input_device)

        # THEN
        self.assertEqual(expected, line)

    async def test_special_characters(self):
        # GIVEN
        under_test = KeyEventReader()
        expected = "+.,*/-?"
        input_events = self.generate_input_event_sequence(expected)
        input_device = Mock()
        input_device.read_loop = self.fake_input_loop(input_events)

        # WHEN
        line = under_test.read_line(input_device)

        # THEN
        self.assertEqual(expected, line)

    async def test_none_event(self):
        # GIVEN
        under_test = KeyEventReader()
        unexpected = "0"
        expected = "1"
        input_events = self.generate_input_event_sequence(unexpected + expected)
        input_events[0] = None
        input_events[1] = None

        input_device = Mock()
        input_device.read_loop = self.fake_input_loop(input_events)

        # WHEN
        line = under_test.read_line(input_device)

        # THEN
        self.assertEqual(expected, line)

    async def test_event_without_keystate_attribute(self):
        # GIVEN
        under_test = KeyEventReader()
        unexpected = "0"
        input_events_without_keystate = self.generate_input_event_sequence(unexpected)
        for event in input_events_without_keystate:
            delattr(event, "keystate")

        expected = "1"
        input_events = self.generate_input_event_sequence(expected)

        input_events = input_events + input_events_without_keystate

        input_device = Mock()
        input_device.read_loop = self.fake_input_loop(input_events)

        # WHEN
        line = under_test.read_line(input_device)

        # THEN
        self.assertEqual(expected, line)

    def _read(self, input_events: List[InputEvent]) -> str:
        under_test = KeyEventReader()
        input_device = Mock()
        input_device.read_loop = self.fake_input_loop(input_events)
        return under_test.read_line(input_device)

    def _press(self, keycode: str, states=(KeyEvent.key_down, KeyEvent.key_up)) -> List[InputEvent]:
        return [self.mock_input_event(keycode=keycode, keystate=state) for state in states]

    async def test_backspace_removes_one_character(self):
        # GIVEN
        input_events = self.generate_input_event_sequence("12", finish_line=False) \
                       + self._press("KEY_BACKSPACE") \
                       + self.generate_input_event_sequence("3")

        # WHEN
        line = self._read(input_events)

        # THEN
        self.assertEqual("13", line)

    async def test_backspace_hold_is_ignored(self):
        # GIVEN
        input_events = self.generate_input_event_sequence("123", finish_line=False) \
                       + self._press("KEY_BACKSPACE",
                                     states=(KeyEvent.key_down, KeyEvent.key_hold, KeyEvent.key_hold, KeyEvent.key_up)) \
                       + self.generate_input_event_sequence("4")

        # WHEN
        line = self._read(input_events)

        # THEN
        self.assertEqual("124", line)

    async def test_keys_that_are_no_characters_add_nothing(self):
        # GIVEN
        input_events = self.generate_input_event_sequence("1", finish_line=False)
        for keycode in ["KEY_TAB", "KEY_LEFTCTRL", "KEY_CAPSLOCK", "KEY_F1", "KEY_ESC", "KEY_UP"]:
            input_events += self._press(keycode)
        # also while Shift is held
        input_events += [self.mock_input_event(keycode="KEY_LEFTSHIFT", keystate=KeyEvent.key_down)] \
                        + self._press("KEY_TAB") \
                        + self._press("KEY_A") \
                        + [self.mock_input_event(keycode="KEY_LEFTSHIFT", keystate=KeyEvent.key_up)]
        input_events += self.generate_input_event_sequence("2")

        # WHEN
        line = self._read(input_events)

        # THEN
        self.assertEqual("1A2", line)

    async def test_letters_and_shifted_symbols(self):
        # GIVEN
        input_events = self._press("KEY_A") + self._press("KEY_Z") + self._press("KEY_SPACE") \
                       + [self.mock_input_event(keycode="KEY_RIGHTSHIFT", keystate=KeyEvent.key_down)] \
                       + self._press("KEY_B") + self._press("KEY_1") + self._press("KEY_MINUS") \
                       + self._press("KEY_SLASH") + self._press("KEY_LEFTBRACE") \
                       + [self.mock_input_event(keycode="KEY_RIGHTSHIFT", keystate=KeyEvent.key_up)] \
                       + self._press("KEY_GRAVE") + self._press("KEY_DOWN") \
                       + self.generate_input_event_sequence("")

        # WHEN
        line = self._read(input_events)

        # THEN
        self.assertEqual("az B!_?{`\n", line)

    async def test_alt_code(self):
        # GIVEN: Alt + 6 5 is "A", an unknown key while Alt is held adds nothing
        input_events = self.generate_input_event_sequence("1", finish_line=False) \
                       + [self.mock_input_event(keycode="KEY_LEFTALT", keystate=KeyEvent.key_down)] \
                       + self._press("KEY_KP6") + self._press("KEY_TAB") + self._press("KEY_KP5") \
                       + [self.mock_input_event(keycode="KEY_LEFTALT", keystate=KeyEvent.key_up)] \
                       + self.generate_input_event_sequence("2")

        # WHEN
        line = self._read(input_events)

        # THEN
        self.assertEqual("1A2", line)
