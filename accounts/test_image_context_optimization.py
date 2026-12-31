from types import SimpleNamespace

from django.test import SimpleTestCase

from accounts.ai_engine import select_relevant_image_message


class ImageContextOptimizationTests(SimpleTestCase):

    def message(self, content="", image=False, role="user"):

        return SimpleNamespace(
            role=role,
            content=content,
            image_public_id="test-image" if image else "",
        )

    def test_empty_history(self):
        self.assertIsNone(select_relevant_image_message([]))

    def test_text_only(self):
        messages = [self.message("Hello")]
        self.assertIsNone(select_relevant_image_message(messages))

    def test_new_image(self):
        image = self.message("Look at this", image=True)
        self.assertIs(select_relevant_image_message([image]), image)

    def test_image_without_caption(self):
        image = self.message(image=True)
        self.assertIs(select_relevant_image_message([image]), image)

    def test_latest_image_selected(self):
        first = self.message("First", image=True)
        second = self.message("Second", image=True)
        self.assertIs(
            select_relevant_image_message([first, second]),
            second,
        )

    def test_thank_you_does_not_reload_image(self):
        messages = [
            self.message("Look", image=True),
            self.message("Thank you"),
        ]
        self.assertIsNone(select_relevant_image_message(messages))

    def test_unrelated_conversation(self):
        messages = [
            self.message("Look", image=True),
            self.message("Tell me a joke"),
        ]
        self.assertIsNone(select_relevant_image_message(messages))

    def test_explicit_image_reference(self):
        image = self.message("Look", image=True)
        messages = [
            image,
            self.message("Hello"),
            self.message("Explain that picture again"),
        ]
        self.assertIs(select_relevant_image_message(messages), image)

    def test_immediate_followup(self):
        image = self.message("Look", image=True)
        messages = [
            image,
            self.message("What do you think?"),
        ]
        self.assertIs(select_relevant_image_message(messages), image)

    def test_explanation_followup(self):
        image = self.message("Look", image=True)
        messages = [
            image,
            self.message("Explain that"),
        ]
        self.assertIs(select_relevant_image_message(messages), image)

    def test_assistant_message_between_followup(self):
        image = self.message("Look", image=True)
        messages = [
            image,
            self.message("I can see it", role="assistant"),
            self.message("Look closer"),
        ]
        self.assertIs(select_relevant_image_message(messages), image)

    def test_old_implicit_reference(self):
        messages = [
            self.message("Look", image=True),
            self.message("Let's discuss football"),
            self.message("What do you think?"),
        ]
        self.assertIsNone(select_relevant_image_message(messages))

    def test_case_insensitive_reference(self):
        image = self.message("Look", image=True)
        messages = [
            image,
            self.message("EXPLAIN THE PICTURE"),
        ]
        self.assertIs(select_relevant_image_message(messages), image)

    def test_reference_without_image(self):
        messages = [self.message("Explain the picture")]
        self.assertIsNone(select_relevant_image_message(messages))

    def test_assistant_image_not_selected(self):
        messages = [
            self.message(image=True, role="assistant"),
            self.message("Explain the picture"),
        ]
        self.assertIsNone(select_relevant_image_message(messages))
