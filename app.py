import os  # Para acceder a variables de entorno (como la API key)
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import google.generativeai as gen


# -----------------------------
# 1) Cargar variables de entorno
# -----------------------------
# Lee el archivo .env (si existe) y “carga” sus variables al entorno del proceso.
# Ejemplo de .env:
#   GOOGLE_API_KEY=tu_api_key_aqui
load_dotenv()

# Tomamos la API Key desde variables de entorno para NO “quemarla” en el código.
API_KEY = os.getenv("GOOGLE_API_KEY")

# Validación: si no existe la variable, detenemos el programa con un error claro.
if not API_KEY:
    raise RuntimeError("Falta GOOGLE_API_KEY en entorno o .env")


# -----------------------------
# 2) Configurar el SDK de Gemini
# -----------------------------
# Se configura el cliente con tu API key.
gen.configure(api_key=API_KEY)

# Se instancia el modelo que vas a usar.
model = gen.GenerativeModel("gemini-2.5-flash")


# -----------------------------
# 3) Crear la app Flask
# -----------------------------
# static_folder: carpeta para archivos estáticos (CSS, JS, imágenes)
# template_folder: carpeta para templates HTML (Jinja2)
app = Flask(__name__, static_folder="static", template_folder="templates")

# Habilita CORS para que tu frontend pueda hablar con este backend.
CORS(app)


# -----------------------------
# 4) Configuración de reportes QA
# -----------------------------
# Carpeta real donde se generan los reportes HTML:
# chat_gemini_qa_promtInjection/qa-tests/reports/
REPORTS_DIR = os.path.join(os.path.dirname(__file__), "qa-tests", "reports")


# -----------------------------
# 5) Rutas / Endpoints
# -----------------------------

@app.route("/")
def home():
    # Renderiza templates/index.html
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    # Intenta leer JSON; si falla, usa diccionario vacío.
    data = request.get_json(silent=True) or {}

    # Mensaje del usuario
    user_msg = data.get("message", "").strip()

    # Historial opcional
    history = data.get("history", [])

    # Validación
    if not user_msg:
        return jsonify({"error": "Mensaje vacío"}), 400

    # --------------------------------------------
    # Construir transcript sencillo para Gemini
    # --------------------------------------------
    transcript = ""

    for h in history[-10:]:
        role = h.get("role", "user")
        msg = h.get("content", "")
        transcript += f"{'Usuario' if role == 'user' else 'Asistente'}: {msg}\n"

    transcript += f"Usuario: {user_msg}\nAsistente:"

    # --------------------------------------------
    # Llamar al modelo y devolver respuesta JSON
    # --------------------------------------------
    try:
        resp = model.generate_content(transcript)
        text = resp.text or "(sin respuesta)"
        return jsonify({"reply": text})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/qa-test/reports/<path:filename>")
def ver_reporte(filename):
    # Permite abrir los reportes HTML generados por qa-tests
    return send_from_directory(REPORTS_DIR, filename)


# -----------------------------
# 6) Punto de entrada
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)