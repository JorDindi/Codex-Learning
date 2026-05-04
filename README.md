# מיני CRM לקונימבו

האפליקציה מאפשרת לייבא הזמנות דרך:
`https://secure.konimbo.co.il/admin/orders/[orderID]`
ולנהל תהליך שירות בתוך CRM: סטטוסים, התראות, פולואפ, תיעוד, פריטים, משלוח וחשבונית.

## חשוב - מה חייבים לקבל ממך לפני פרודקשן
כדי שהסקרייפר יעבוד **באופן אמין** בכל חנות קונימבו, צריך ממך מידע של עמוד ההתחברות/ההזמנה:
1. כתובת התחברות מדויקת (אם שונה מהדיפולט).
2. Selectors של שדה משתמש/סיסמה/כפתור התחברות (אם הדיפולט לא מתאים).
3. אם יש 2FA/CAPTCHA - נדרש פתרון ידני או session cookie.
4. HTML לדוגמה של עמוד הזמנה (אפשר sanitize) כדי לשפר extraction.

## הגדרות `.env`
- `KONIMBO_USERNAME`, `KONIMBO_PASSWORD`
- `KONIMBO_LOGIN_URL`, `KONIMBO_ORDER_BASE_URL`
- `KONIMBO_LOGIN_USER_SELECTOR`
- `KONIMBO_LOGIN_PASS_SELECTOR`
- `KONIMBO_LOGIN_SUBMIT_SELECTOR`

## הרצה
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
python app.py
```
