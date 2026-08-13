# Nova Alexa bridge

Nova exposes a protected command endpoint for an Alexa Custom Skill or a relay:

`POST /api/alexa/command`

Headers:

`X-Nova-Bridge-Token: <token shown in the Nova HUD>`

Body:

```json
{"utterance": "open Chrome on Windows"}
```

The response contains a short `speech` value intended for Alexa to say. Nova accepts only these operations through this endpoint: macOS app control/status, screenshots, Windows app/power controls, and Home Assistant device/scene actions. Terminal and raw PowerShell commands are intentionally blocked.

## Connect an Echo

1. Create a **Custom Skill** named Nova in the Alexa Developer Console.
2. Give it a `NovaCommandIntent` that captures a command utterance and forwards it to the endpoint above.
3. Put a public HTTPS relay or AWS Lambda/API Gateway in front of Nova. Do not expose port 8000 directly to the internet.
4. The relay must add the bridge token from Nova's Alexa Bridge panel and forward the request over HTTPS.
5. Test with: “Alexa, ask Nova to open Chrome on my Mac” or “Alexa, ask Nova to turn on the living room light.”

For Home Assistant, configure its local URL and a long-lived access token in the Nova HUD first. Alexa can continue to control the same devices through its existing Home Assistant/Alexa integration, while Nova controls them directly through Home Assistant.
