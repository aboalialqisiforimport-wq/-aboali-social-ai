from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# إنشاء تطبيق الخادم
app = FastAPI(
    title="ABOALI SOCIAL AI",
    description="الخادم الرئيسي للمساعد الذكي",
    version="1.0.0"
)

# السماح للواجهة بالاتصال بالخادم أثناء مرحلة التطوير
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)

# نموذج استقبال أوامر المستخدم
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)

# الصفحة الرئيسية للخادم
@app.get("/")
def home():
    return {
        "name": "ABOALI SOCIAL AI",
        "status": "الخادم يعمل",
        "message": "مرحباً بك في الخادم الرئيسي"
    }

# فحص حالة الخادم
@app.get("/api/health")
def health():
    return {
        "status": "جاهز",
        "assistant": "ABOALI SOCIAL AI"
    }

# استقبال أوامر المستخدم
@app.post("/api/chat")
def chat(request: ChatRequest):
    user_message = request.message.strip()

    if not user_message:
        return {
            "success": False,
            "message": "يرجى كتابة طلبك"
        }

    return {
        "success": True,
        "received_message": user_message,
        "reply": "تم استلام طلبك بنجاح. لم يتم ربط نموذج الذكاء الاصطناعي بعد.",
        "ai_connected": False
    } 
  @app.get("/api/ai/discover")
async def ai_discover():
    return await discover_all()
