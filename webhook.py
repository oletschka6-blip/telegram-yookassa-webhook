from flask import Flask, request, jsonify
from yookassa import Payment
import os
from dotenv import load_dotenv
from utils import update_balance, get_user


load_dotenv()

app = Flask(__name__)

@app.route('/yookassa_webhook', methods=['POST'])
async def yookassa_webhook():
    try:
        # Получаем данные из запроса
        payload = request.json
        
        # Получаем подпись из заголовка
        signature = request.headers.get('X-Yookassa-Signature')
        
        # Проверяем подпись
        payment_id = payload['object']['id']
        payment = Payment.find_one(payment_id)
        
        if not payment.verify_webhook_signature(
            signature,
            request.data,
            os.getenv("YOOKASSA_SECRET_KEY")
        ):
            return jsonify({"error": "Invalid signature"}), 400
            
        # Обрабатываем только успешные платежи
        if payload['event'] == 'payment.succeeded':
            user_id = payload['object']['metadata']['user_id']
            gens = payload['object']['metadata']['gens']
            
            # Обновляем баланс пользователя
            update_balance(user_id, gens)
            
            # Отправляем уведомление пользователю
            try:
                await bot.send_message(
                    chat_id=user_id,
                    text=f"Платеж успешно обработан! На ваш счет зачислено {gens} генераций."
                )
            except Exception as e:
                logger.error(f"Ошибка отправки уведомления: {e}")
            
            return jsonify({"status": "success"}), 200
        
        return jsonify({"status": "received"}), 200
    
    except Exception as e:
        logger.error(f"Ошибка обработки вебхука: {e}")
        return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)