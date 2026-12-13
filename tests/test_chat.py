"""2.c — Verify follow-up routing without calling Groq or opening the index."""
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def test_follow_up_uses_prior_user_topic_only_and_respects_clear():
    with patch("orchestration.workflow.build_workflow") as workflow, patch("chromadb.PersistentClient") as db:
        db.return_value.get_collection.return_value.count.return_value = 137
        graph = workflow.return_value
        graph.invoke.return_value = dict(answer="Generated content", review={}, evidence=[])
        app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=30).run()
        topic = "What does Grade 6 mathematics say about fractions?"
        follow_up = "Can you explain that with an example?"
        app.chat_input[0].set_value(topic).run()
        app.chat_input[0].set_value(follow_up).run()
        request = graph.invoke.call_args.args[0]["question"]
        assert topic in request and follow_up in request and "Generated content" not in request
        fresh = "What is the capital of Japan?"
        app.chat_input[0].set_value(fresh).run()
        assert graph.invoke.call_args.args[0]["question"] == fresh
        app.button(key="clear_conversation").click().run()
        app.chat_input[0].set_value(follow_up).run()
        assert graph.invoke.call_args.args[0]["question"] == follow_up
        assert not app.exception and not app.error
