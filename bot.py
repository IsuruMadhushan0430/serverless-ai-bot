import json
import os
import logging
import requests
from typing import Dict, Any

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
HF_API_KEY = os.environ.get("HF_API_KEY")

# The Router requires a model on every chat-completions request. Keep a
# code-level fallback in case an empty HF_MODEL environment variable is set.
DEFAULT_HF_MODEL = "Qwen/Qwen2.5-7B-Instruct-1M"
HF_MODEL = (os.environ.get("HF_MODEL") or "").strip() or DEFAULT_HF_MODEL
HF_API_URL = os.environ.get(
    "HF_API_URL",
    "https://router.huggingface.co/v1/chat/completions"
)

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda entry point.
    Receives webhook from Telegram, processes with Hugging Face, returns response.
    """
    try:
        logger.info(f"Received event: {json.dumps(event)}")
        
        body = json.loads(event.get('body', '{}'))
        
        message = body.get('message', {})
        chat_id = message.get('chat', {}).get('id')
        user_message = message.get('text', '').strip()

        if not chat_id:
            logger.warning("No chat_id found in message")
            return {'statusCode': 200, 'body': 'OK'}
        
        if not user_message:
            logger.info("Empty message received, ignoring")
            return {'statusCode': 200, 'body': 'OK'}
        
        logger.info(f"Processing message from {chat_id}: {user_message[:50]}...")
        
        bot_reply = get_hf_response(user_message)
        
        send_telegram_message(chat_id, bot_reply)
        
        return {
            'statusCode': 200,
            'body': json.dumps({'status': 'success'})
        }
        
    except Exception as e:
        logger.error(f"Error in lambda_handler: {str(e)}", exc_info=True)

        try:
            body = json.loads(event.get('body', '{}'))
            chat_id = body.get('message', {}).get('chat', {}).get('id')
            if chat_id:
                send_telegram_message(chat_id, "❌ Sorry, I encountered an error. Please try again later.")
        except:
            pass
        
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def get_hf_response(user_message: str) -> str:
    """
    Call Hugging Face Inference API to get a response.
    FREE - uses open-source models!
    """
    if not HF_API_KEY:
        logger.error("HF_API_KEY environment variable not set")
        return "❌ Hugging Face API key not configured. Get one at huggingface.co/settings/tokens"
    
    try:
        headers = {
            "Authorization": f"Bearer {HF_API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        payload = {
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful chatbot. Reply in the same language as the user. "
                        "Do not translate the user's message. If the user asks for weather, "
                        "say you do not have live weather data and ask for a city name."
                    ),
                },
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
            "max_tokens": 300,
            "temperature": 0.7,
            "stream": False,
        }
        payload["model"] = HF_MODEL

        response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=60)

        if response.status_code == 200:
            result = response.json()

            bot_reply = extract_chat_completion_text(result)

            if not bot_reply:
                logger.error("HF API returned a successful response without message content: %s", result)
                return "Sorry, the AI returned an empty response. Please try again."

            if bot_reply.lower().startswith(user_message.lower()):
                bot_reply = bot_reply[len(user_message):].strip()

            if len(bot_reply) > 500:
                bot_reply = bot_reply[:500] + "..."

            logger.info(f"Hugging Face response received from {HF_API_URL}: {bot_reply[:50]}...")
            return bot_reply

        logger.error(f"HF API error from {HF_API_URL}: {response.status_code} - {response.text}")

        if response.status_code == 503:
            return "⏳ The AI model is waking up... Please try again in 30 seconds."
        if response.status_code == 429:
            return "⏳ Hugging Face rate limit reached. Please try again shortly."

        return f"❌ AI service error: {response.status_code}"
            
    except requests.exceptions.Timeout:
        logger.error("Hugging Face API timeout")
        return "⏳ AI service is taking too long. Please try again."
    except requests.exceptions.RequestException as e:
        logger.error(f"Hugging Face network error: {str(e)}", exc_info=True)
        return f"❌ AI service is temporarily unreachable: {str(e)[:100]}"
    except Exception as e:
        logger.error(f"Hugging Face API error: {str(e)}", exc_info=True)
        return f"❌ AI service error: {str(e)[:100]}"

def extract_content_text(content: Any) -> str:
    """Extract text from either a string or OpenAI-style content parts."""
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, dict):
        # Some providers return one content object rather than a list of parts.
        for key in ("text", "content", "value"):
            text = extract_content_text(content.get(key))
            if text:
                return text
        return ""

    if isinstance(content, list):
        parts = []
        for part in content:
            text = extract_content_text(part)
            if text:
                parts.append(text)
        return "".join(parts).strip()

    return ""


def extract_model_text(result: Any) -> str:
    """
    Normalize common Hugging Face response shapes into reply text.
    """
    if isinstance(result, list) and len(result) > 0:
        return extract_model_text(result[0])

    if isinstance(result, dict):
        for key in ("generated_text", "translation_text", "summary_text", "answer"):
            text = extract_content_text(result.get(key))
            if text:
                return text

    return ""

def extract_chat_completion_text(result: Any) -> str:
    """
    Normalize OpenAI-compatible chat completion payloads.
    """
    if isinstance(result, dict):
        choices = result.get("choices", [])
        if isinstance(choices, list) and choices:
            first_choice = choices[0]
            if isinstance(first_choice, dict):
                message = first_choice.get("message", {})
                if isinstance(message, dict):
                    text = extract_content_text(message.get("content"))
                    if text:
                        return text

                text = extract_content_text(first_choice.get("text"))
                if text:
                    return text

        for key in ("generated_text", "translation_text", "summary_text", "answer"):
            text = extract_content_text(result.get(key))
            if text:
                return text

    return extract_model_text(result)

def send_telegram_message(chat_id: int, text: str) -> bool:
    """
    Send a message to Telegram chat via Bot API.
    """
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN environment variable not set")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            'chat_id': chat_id,
            'text': text
        }
        
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            logger.info(f"Message sent to chat {chat_id}")
            return True
        else:
            logger.error(f"Failed to send message: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending Telegram message: {str(e)}", exc_info=True)
        return False
