from enum import StrEnum
from typing import Literal

from pydantic import BaseModel


class ActionType(StrEnum):
    SUBSCRIBE = "subscribe"
    DETECT_TREND = "detect_trend"
    SEND_ALERT = "send_alert"


class SubscribeInput(BaseModel):
    action: Literal[ActionType.SUBSCRIBE]
    userId: str
    topics: list[str]


class DetectTrendInput(BaseModel):
    action: Literal[ActionType.DETECT_TREND]
    series: list[float]


class AlertInput(BaseModel):
    title: str
    body: str | None = None
    confidence: float
    topic: str


class SendAlertInput(BaseModel):
    action: Literal[ActionType.SEND_ALERT]
    alert: AlertInput


LegalMonitorInput = SubscribeInput | DetectTrendInput | SendAlertInput


class SubscribeOutput(BaseModel):
    userId: str
    subscribed: list[str]


class DetectTrendOutput(BaseModel):
    trend: Literal["rising", "falling", "stable", "insufficient_data"]
    score: float


class SendAlertOutput(BaseModel):
    sent: bool
    summary: str | None = None
    sentAt: str | None = None
    reason: str | None = None


LegalMonitorOutput = SubscribeOutput | DetectTrendOutput | SendAlertOutput