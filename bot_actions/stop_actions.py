from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

# ROS2 (lazy init para evitar problema no import)
import threading
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from std_msgs.msg import Bool

class _Ros2StopBridgeLazy:
    _lock = threading.Lock()
    _ready = False
    _node = None
    _pub = None

    @classmethod
    def ensure_ready(cls):
        with cls._lock:
            if cls._ready:
                return
            if not rclpy.ok():
                rclpy.init(args=None)
            cls._node = Node('rasa_actions_stop_bridge')
            qos = QoSProfile(
                depth=1,
                history=HistoryPolicy.KEEP_LAST,
                reliability=ReliabilityPolicy.RELIABLE,
                durability=DurabilityPolicy.TRANSIENT_LOCAL,  # latched
            )
            cls._pub = cls._node.create_publisher(Bool, '/stop_follow', qos)
            # Estado inicial: False
            cls._pub.publish(Bool(data=False))
            cls._ready = True

    @classmethod
    def publish(cls, value: bool):
        cls.ensure_ready()
        cls._pub.publish(Bool(data=bool(value)))

class ActionStopAll(Action):
    def name(self) -> Text:
        return "action_stop_all"

    def run(self,
            dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        try:
            _Ros2StopBridgeLazy.publish(True)
            dispatcher.utter_message(text="Parando todas as tarefas (sinal enviado ao ROS2).")
        except Exception as e:
            print(f"[action_stop_all] ROS2 publish failed: {e}")
            dispatcher.utter_message(text="Não consegui enviar o sinal de parada ao ROS2.")
        return []
