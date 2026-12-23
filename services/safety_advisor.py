"""Conservative consumer safety guidance based on published official advice."""

from __future__ import annotations

from collections.abc import Mapping


def assess_payment_safety(signals: Mapping[str, bool]) -> dict[str, object]:
    """Explain selected red flags without claiming to verify a payment or person."""
    high_risk_signals = {
        "pin_to_receive": "A UPI PIN should not be needed to receive money or a refund.",
        "qr_to_receive": "Scanning a QR code and entering a UPI PIN is for making a payment, not receiving money.",
        "asked_for_pin_or_otp": "A UPI PIN or OTP should never be shared with another person.",
        "remote_access": "Remote-access or screen-sharing requests can expose your device and payment activity.",
        "approve_request_to_receive": "Approving a collect/payment request can authorize money to leave your account.",
    }
    selected = [message for key, message in high_risk_signals.items() if bool(signals.get(key))]
    urgent_reward = bool(signals.get("urgent_reward"))

    if selected:
        return {
            "level": "warning",
            "title": "Pause. Do not approve this request.",
            "summary": "Your answers include actions that can expose payment credentials or send money.",
            "reasons": selected,
            "next_steps": [
                "Do not scan the QR code, approve the request, share a PIN or OTP, or install an app at the other person's direction.",
                "Open your trusted UPI app yourself and verify the payee name and exact amount before authorizing any payment.",
                "If money was already debited, contact your bank and UPI app immediately. Report financial cyber fraud at 1930 or cybercrime.gov.in.",
            ],
        }

    if urgent_reward:
        return {
            "level": "caution",
            "title": "Pause and verify through a trusted channel.",
            "summary": "Urgency or an unexpected reward is a warning sign, but this check cannot confirm whether the request is fraudulent.",
            "reasons": ["The request uses urgency or an unexpected reward to influence your decision."],
            "next_steps": [
                "Do not use a phone number or link supplied in the message to verify the claim.",
                "Contact the organisation using its official app, website, or the number on your bank card.",
                "Review the payee name and amount in your own UPI app before approving a payment.",
            ],
        }

    return {
        "level": "information",
        "title": "No listed warning sign was selected.",
        "summary": "That does not establish that the person, request, or payment is safe.",
        "reasons": [],
        "next_steps": [
            "Verify the person's identity through a separate trusted channel.",
            "Check the payee name and exact amount in your own UPI app before approving a payment.",
            "Never share a UPI PIN or OTP with another person.",
        ],
    }
