# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Words of the catalog that named a thing their reader does not know, set a pace for its work or shouted.

A controller is a session of its own that never sees a plugin; an author is told what a repair must
keep and what the verifier does, not in which order to repair; a judge is told to run every check in
the words of every other sentence it reads.
"""
import unittest

from nanolize import prompts, rewrite_policy


class ReaderWordsTests(unittest.TestCase):
    def test_the_controller_guide_speaks_of_nanolize_and_of_no_plugin(self):
        text = prompts.text("controller.guide")
        self.assertIn("with nanolize's own kernels", text)
        self.assertIn("advice.next is nanolize's repair policy", text)
        self.assertNotIn("plugin", text)

    def test_the_author_is_told_what_a_repair_keeps_and_not_its_pace(self):
        text = prompts.text("author.prompt")
        self.assertNotIn("one root cause", text)
        self.assertIn("Local code growth is allowed; defer unrelated simplification.", text)
        self.assertIn("Preserve every other selected behavior", text)
        # Nor in either instruction a feedback carries (repair_strategy.instruction: rewrite.safe_feedback's and
        # the stage's), each of which said it too. What a repair may change stays where the policy says it.
        for name, kept in (("author.feedback.repair", "Do not treat an unmet token target as a reason to stop repair."),
                           ("author.feedback.behavior_repair", "Add code locally when necessary")):
            self.assertNotIn("one root cause", prompts.text(name))
            self.assertIn(kept, prompts.text(name))
        self.assertIn("necessary shared dependencies", "\n".join(rewrite_policy.policy_instructions()))

    def test_the_judge_is_told_to_run_every_check_without_capitals(self):
        text = prompts.text("judge.prompt")
        self.assertIn("Run every supplied check with the frozen acceptance_runner below", text)
        self.assertNotIn("EVERY", text)


if __name__ == "__main__":
    unittest.main()
