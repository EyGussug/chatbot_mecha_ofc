# actions.py
from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

#Embendings 
import os
import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer
import requests
from pathlib import Path
from functools import lru_cache

class ActionListCriteria(Action):
    def name(self) -> Text:
        return "action_list_criteria"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        criteria = ["Task completion", "Interaction quality", "Response time", "Autonomy"]
        response = "Here are some scoring criteria:\n- " + "\n- ".join(criteria)
        dispatcher.utter_message(text=response)
        return []

# Fallback
class ActionCustomFallback(Action):
    def name(self) -> Text:
        return "action_custom_fallback"

    @lru_cache(maxsize=1)
    def _get_embedder(self):
        return SentenceTransformer("all-MiniLM-L6-v2")

    @lru_cache(maxsize=1)
    def _get_index_and_docs(self):
        # files are in the project root (../faq_index.faiss from actions/)
        project_dir = Path(__file__).resolve().parent.parent
        index_path = project_dir / "faq_index.faiss"
        docs_path = project_dir / "faq_docs.pkl"

        if not index_path.exists() or not docs_path.exists():
            raise FileNotFoundError("FAISS index or docs file not found.")

        index = faiss.read_index(str(index_path))
        with open(docs_path, "rb") as f:
            docs = pickle.load(f)
        return index, docs

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:

        query = tracker.latest_message.get("text", "")

        # embeddings
        model = self._get_embedder()
        q_emb = model.encode([query]).astype("float32")

        # retrieval
        try:
            index, docs = self._get_index_and_docs()
        except Exception as e:
            print(f"[fallback] index load failed: {e}")
            dispatcher.utter_message(text="Knowledge base not available.")
            return []

        if not docs:
            dispatcher.utter_message(text="Knowledge base is empty.")
            return []

        k = 1
        D, I = index.search(np.array(q_emb), k=k)
        idx = int(I[0][0])
        if idx < 0 or idx >= len(docs):
            dispatcher.utter_message(text="I couldn't retrieve relevant context.")
            return []

        context = docs[idx]

        prompt = f"""
You are a RoboCup assistant bot. Answer the user's question using ONLY the context below.
Context:
---
{context}
---
User question: {query}
""".strip()

        # Config from env (optional)
        host = os.getenv("LLM_HOST", "http://127.0.0.1:11434")
        model_name = os.getenv("LLM_MODEL", "mistral")
        timeout_s = float(os.getenv("LLM_TIMEOUT_S", "30"))

        try:
            r = requests.post(
                f"{host}/api/generate",
                json={
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"num_predict": 128, "temperature": 0.2, "top_p": 0.9},
                    "keep_alive": "10m",
                },
                timeout=float(timeout_s),
            )
            r.raise_for_status()
            answer = (r.json().get("response") or "").strip()
            if not answer:
                raise ValueError("Empty LLM response")
            dispatcher.utter_message(text=answer)
        except Exception as e:
            print(f"[fallback] ollama request failed: {e}")
            dispatcher.utter_message(
                text="Sorry, I was not able to generate an appropriate answer. Could you repeat the question?"
            )

        return []
    
# --- ROS2 Humble bridge for "stop_follow" boolean trigger ---
import atexit
import threading
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool

class _Ros2StopBridge:
    """Singleton bridge to ROS2 for publishing Bool to '/stop_follow'."""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_ros()
            return cls._instance

    def _init_ros(self):
        if not rclpy.ok():
            rclpy.init(args=None)
            atexit.register(lambda: rclpy.shutdown() if rclpy.ok() else None)

        self._node = Node('rasa_actions_stop_bridge')

        qos = QoSProfile(
            depth=1,
            history=HistoryPolicy.KEEP_LAST,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,  # latched
        )
        self._pub = self._node.create_publisher(Bool, '/stop_follow', qos)
        self.publish(False)  # estado inicial

    def publish(self, value: bool):
        msg = Bool()
        msg.data = bool(value)
        self._pub.publish(msg)

_ros_bridge = _Ros2StopBridge()


# --- teste mínimo: registrar a action_stop_all sem ROS ---
from rasa_sdk import Action
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk import Tracker
from typing import Any, Text, Dict, List

class ActionStopAll(Action):
    def name(self) -> Text:
        return "action_stop_all"

    def run(self,
            dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        dispatcher.utter_message(text="[teste] stop_all acionada")
        return []
