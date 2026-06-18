"""
Monitor de Seguranca - Sistema de Vigilancia de Acesso
Registra: horario, IP/rede, tentativas de senha, foto ao logar
"""

import os
import sys
import json
import time
import hashlib
import socket
import getpass
import datetime
import platform
import subprocess
import threading
from pathlib import Path

# Tenta importar libs opcionais
try:
    import cv2
    CAMERA_AVAILABLE = True
except ImportError:
    CAMERA_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


# --- Input de senha multiplataforma ---

def safe_getpass(prompt):
    """
    Solicita senha de forma segura.
    Usa getpass se possivel; senao, usa input com aviso no VS Code/terminal problematico.
    """
    try:
        return getpass.getpass(prompt)
    except (KeyboardInterrupt, EOFError, OSError):
        # Em terminais que nao suportam getpass (VS Code, alguns PowerShell)
        print("\n  [!] Terminal sem suporte a ocultacao de senha.")
        clean_prompt = prompt.strip()
        senha = input(clean_prompt + " (visivel): ").strip()
        return senha


# --- Configuracao ---

BASE_DIR = Path(__file__).parent
LOG_FILE = BASE_DIR / "logs" / "acessos.json"
FOTO_DIR = BASE_DIR / "fotos"
CONFIG_FILE = BASE_DIR / "config.json"

MAX_TENTATIVAS = 3          # bloqueio apos N falhas
JANELA_BLOQUEIO = 300       # segundos bloqueado apos exceder tentativas


# --- Utilitarios ---

def criar_diretorios():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    FOTO_DIR.mkdir(parents=True, exist_ok=True)


def hash_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()


def carregar_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}


def salvar_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


# --- Rede / IP ---

def obter_info_rede():
    info = {"ip_local": "desconhecido", "hostname": socket.gethostname(), "interfaces": []}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        info["ip_local"] = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    if PSUTIL_AVAILABLE:
        try:
            for nome, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == socket.AF_INET and addr.address != "127.0.0.1":
                        info["interfaces"].append({"interface": nome, "ip": addr.address})
        except Exception:
            pass

    return info


# --- Camera ---

def tirar_foto(motivo="acesso"):
    """Captura foto pela webcam e salva. Retorna caminho ou None."""
    if not CAMERA_AVAILABLE:
        return None
    try:
        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            return None
        time.sleep(0.5)
        ret, frame = cam.read()
        cam.release()
        if not ret:
            return None
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        nome = FOTO_DIR / f"{motivo}_{ts}.jpg"
        cv2.imwrite(str(nome), frame)
        return str(nome)
    except Exception:
        return None


def get_face_detector():
    """Retorna o detector Haar Cascade para faces ou None."""
    if not CAMERA_AVAILABLE:
        return None
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    if not os.path.exists(cascade_path):
        return None
    detector = cv2.CascadeClassifier(cascade_path)
    return detector if not detector.empty() else None


def detectar_face(frame):
    detector = get_face_detector()
    if detector is None:
        return None
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(100, 100))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
    return frame[y:y+h, x:x+w]


def capturar_face():
    if not CAMERA_AVAILABLE:
        return None
    try:
        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            return None
        time.sleep(0.5)
        ret, frame = cam.read()
        cam.release()
        if not ret or frame is None:
            return None
        face = detectar_face(frame)
        if face is None:
            return None
        gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
        return cv2.resize(gray, (200, 200))
    except Exception:
        return None


def salvar_face_referencia(face_img):
    face_dir = FOTO_DIR / "face"
    face_dir.mkdir(parents=True, exist_ok=True)
    ref_path = face_dir / "face_referencia.jpg"
    cv2.imwrite(str(ref_path), face_img)
    return ref_path


def carregar_face_referencia(cfg):
    if not CAMERA_AVAILABLE or not cfg.get("face_ativa"):
        return None
    ref_path = cfg.get("face_ref_path")
    if not ref_path:
        return None
    file_path = BASE_DIR / ref_path
    if not file_path.exists():
        return None
    img = cv2.imread(str(file_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None
    return cv2.resize(img, (200, 200))


def comparar_face(face_atual, face_ref):
    if face_atual is None or face_ref is None or face_atual.shape != face_ref.shape:
        return False
    diff = cv2.absdiff(face_atual, face_ref)
    score = cv2.mean(diff)[0]
    return score < 45.0


def registrar_face_referencia(cfg):
    print("\n  [FACE] Registrando seu rosto para reconhecimento facial.")
    face = None
    for tentativa in range(3):
        print(f"    {tentativa + 1}/3 - Posicione o rosto na frente da webcam e pressione Enter.")
        input("      Pronto? Enter para capturar...")
        face = capturar_face()
        if face is not None:
            break
        print("      [!] Rosto nao detectado. Ajuste a iluminacao e tente novamente.\n")
    if face is None:
        print("  [X] Nao foi possivel capturar uma face. O reconhecimento facial foi desativado.")
        cfg["face_ativa"] = False
        cfg.pop("face_ref_path", None)
        return cfg
    ref_path = salvar_face_referencia(face)
    cfg["face_ref_path"] = str(ref_path.relative_to(BASE_DIR))
    print(f"  [OK] Reconhecimento facial ativo. Referencia salva em: {ref_path}")
    return cfg


def verificar_face(cfg):
    if not CAMERA_AVAILABLE or not cfg.get("face_ativa"):
        return None
    face_ref = carregar_face_referencia(cfg)
    if face_ref is None:
        return None
    print("  [FACE] Verificando rosto...")
    face_atual = capturar_face()
    if face_atual is None:
        print("  [!] Nao foi possivel detectar o rosto no momento.")
        return None
    if comparar_face(face_atual, face_ref):
        print("  [OK] Reconhecimento facial confirmado.")
        return True
    print("  [X] Face nao reconhecida.")
    return False


# --- Log ---

def registrar_evento(tipo, usuario, sucesso, detalhes=None):
    """Persiste um evento de acesso no JSON de logs."""
    evento = {
        "timestamp": datetime.datetime.now().isoformat(),
        "tipo": tipo,
        "usuario": usuario,
        "sucesso": sucesso,
        "plataforma": platform.system(),
        "rede": obter_info_rede(),
        "detalhes": detalhes or {}
    }

    logs = []
    if LOG_FILE.exists():
        with open(LOG_FILE) as f:
            try:
                logs = json.load(f)
            except Exception:
                logs = []

    logs.append(evento)
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)

    return evento


# --- Configuracao inicial (primeiro uso) ---

def configurar_sistema():
    print("\n" + "=" * 55)
    print("  [1]  MONITOR DE SEGURANCA - CONFIGURACAO INICIAL")
    print("=" * 55)
    print("\nNenhuma senha cadastrada. Vamos configurar agora.\n")

    while True:
        senha = safe_getpass("  [2] Defina sua senha de acesso: ")
        confirma = safe_getpass("  [2] Confirme a senha: ")
        if senha == confirma and len(senha) >= 4:
            break
        print("  [X] Senhas nao coincidem ou muito curta (min. 4 chars). Tente novamente.\n")

    nome_usuario = input("  [3] Seu nome de usuario (ex: Dev Abner): ").strip() or "admin"

    cfg = {
        "senha_hash": hash_senha(senha),
        "usuario_principal": nome_usuario,
        "criado_em": datetime.datetime.now().isoformat(),
        "max_tentativas": MAX_TENTATIVAS,
        "camera_ativa": CAMERA_AVAILABLE,
        "face_ativa": CAMERA_AVAILABLE,
        "face_ref_path": None
    }

    if CAMERA_AVAILABLE:
        print("\n  [4] Reconhecimento facial disponivel com sua webcam.")
        escolha = input("  Deseja ativar reconhecimento facial? (s/n) [s]: ").strip().lower() or "s"
        if escolha.startswith("s"):
            cfg = registrar_face_referencia(cfg)
        else:
            cfg["face_ativa"] = False
    else:
        print("\n  [4] Webcam nao disponivel. Reconhecimento facial desativado.")

    salvar_config(cfg)
    print(f"\n  [OK] Configuracao salva! Bem-vindo, {nome_usuario}.\n")
    return cfg


# --- Bloqueio por tentativas ---

def verificar_bloqueio(cfg):
    """Retorna True se o sistema ainda esta em periodo de bloqueio."""
    bloqueio = cfg.get("bloqueado_ate")
    if not bloqueio:
        return False
    bloqueado_ate = datetime.datetime.fromisoformat(bloqueio)
    if datetime.datetime.now() < bloqueado_ate:
        restante = int((bloqueado_ate - datetime.datetime.now()).total_seconds())
        print(f"\n  [BLOQUEADO] Sistema BLOQUEADO. Aguarde {restante}s para tentar novamente.\n")
        return True
    return False


def registrar_tentativa_falha(cfg):
    tentativas = cfg.get("tentativas_falha", 0) + 1
    cfg["tentativas_falha"] = tentativas

    if tentativas >= cfg.get("max_tentativas", MAX_TENTATIVAS):
        bloqueado_ate = datetime.datetime.now() + datetime.timedelta(seconds=JANELA_BLOQUEIO)
        cfg["bloqueado_ate"] = bloqueado_ate.isoformat()
        cfg["tentativas_falha"] = 0
        salvar_config(cfg)
        print(f"\n  [ALERTA] BLOQUEIO ATIVADO por {JANELA_BLOQUEIO//60} minutos apos {tentativas} tentativas!\n")
        registrar_evento("BLOQUEIO", "desconhecido", False, {"tentativas": tentativas})
        return False
    else:
        salvar_config(cfg)
        restantes = cfg.get("max_tentativas", MAX_TENTATIVAS) - tentativas
        print(f"\n  [!] Senha incorreta! {restantes} tentativa(s) restante(s).\n")
        return True


def resetar_tentativas(cfg):
    cfg["tentativas_falha"] = 0
    cfg.pop("bloqueado_ate", None)
    salvar_config(cfg)


# --- Login ---

def fazer_login(cfg):
    print("\n" + "=" * 55)
    print("  [1]  MONITOR DE SEGURANCA - AUTENTICACAO")
    print("=" * 55)
    print(f"  [PC] Host   : {socket.gethostname()}")
    print(f"  [T]  Horario: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"  [IP] IP     : {obter_info_rede()['ip_local']}")
    print("=" * 55 + "\n")

    if verificar_bloqueio(cfg):
        return False

    if cfg.get("face_ativa"):
        face_ok = verificar_face(cfg)
        if face_ok is False:
            registrar_evento(
                "FACE_FALHA", "desconhecido", False,
                {"motivo": "nao_reconhecida"}
            )
            return registrar_tentativa_falha(cfg)
        elif face_ok is None:
            print("  [AVISO] Reconhecimento facial nao disponivel. Prossiga com a senha.\n")

    # Tira foto ANTES de digitar senha (captura tentativa)
    foto_tentativa = None
    if cfg.get("camera_ativa"):
        print("  [CAM] Capturando identificacao visual...")
        foto_tentativa = tirar_foto("tentativa_login")

    senha = safe_getpass("  [KEY] Senha: ")

    if hash_senha(senha) == cfg["senha_hash"]:
        resetar_tentativas(cfg)
        usuario = cfg.get("usuario_principal", "admin")

        detalhes = {}
        if foto_tentativa:
            detalhes["foto"] = foto_tentativa

        ev = registrar_evento("LOGIN_OK", usuario, True, detalhes)
        print(f"\n  [OK] Acesso autorizado! Bem-vindo, {usuario}.")
        print(f"  [T] {ev['timestamp']}")
        if foto_tentativa:
            print(f"  [CAM] Foto salva: {foto_tentativa}")
        return True
    else:
        registrar_evento(
            "LOGIN_FALHA", "desconhecido", False,
            {"foto": foto_tentativa, "ip": obter_info_rede()["ip_local"]}
        )
        return registrar_tentativa_falha(cfg)


# --- Visualizador de logs ---

def exibir_logs(ultimos=10):
    print("\n" + "=" * 65)
    print("  [LISTA]  HISTORICO DE ACESSOS")
    print("=" * 65)

    if not LOG_FILE.exists():
        print("  Nenhum registro encontrado.\n")
        return

    with open(LOG_FILE) as f:
        logs = json.load(f)

    logs_recentes = logs[-ultimos:]
    for ev in reversed(logs_recentes):
        ts = ev.get("timestamp", "?")[:19].replace("T", " ")
        tipo = ev.get("tipo", "?")
        usuario = ev.get("usuario", "?")
        sucesso = "[OK]" if ev.get("sucesso") else "[X]"
        ip = ev.get("rede", {}).get("ip_local", "?")
        foto = ev.get("detalhes", {}).get("foto", "")
        foto_tag = f"  [CAM] {foto}" if foto else ""

        icone = {
            "LOGIN_OK": "[V]",
            "LOGIN_FALHA": "[X]",
            "BLOQUEIO": "[B]",
        }.get(tipo, "[?]")

        print(f"\n  {icone} {sucesso} {tipo:<15} | {ts}")
        print(f"      [USER] {usuario:<20} | [IP] {ip}")
        if foto_tag:
            print(f"     {foto_tag}")

    print("\n" + "=" * 65)
    print(f"  Total de registros: {len(logs)}")
    print("=" * 65 + "\n")


# --- Menu principal ---

def menu_principal(cfg):
    while True:
        print("\n" + "-" * 40)
        print("  [1] MONITOR DE SEGURANCA")
        print("-" * 40)
        print("  1. Ver historico de acessos")
        print("  2. Alterar senha")
        print("  3. Testar camera")
        print("  4. Exportar log (JSON)")
        print("  5. Registrar/reconfigurar reconhecimento facial")
        print("  6. Sair")
        print("-" * 40)

        op = input("  Escolha: ").strip()

        if op == "1":
            n = input("  Quantos registros? [padrao 10]: ").strip()
            exibir_logs(int(n) if n.isdigit() else 10)

        elif op == "2":
            nova = safe_getpass("  Nova senha: ")
            conf = safe_getpass("  Confirme: ")
            if nova == conf and len(nova) >= 4:
                cfg["senha_hash"] = hash_senha(nova)
                salvar_config(cfg)
                print("  [OK] Senha alterada com sucesso!")
            else:
                print("  [X] Senhas nao coincidem ou muito curta.")

        elif op == "3":
            if not CAMERA_AVAILABLE:
                print("  [X] opencv nao disponivel. Instale: pip install opencv-python")
            else:
                print("  [CAM] Testando camera...")
                foto = tirar_foto("teste")
                if foto:
                    print(f"  [OK] Foto salva em: {foto}")
                else:
                    print("  [X] Camera nao encontrada ou sem permissao.")

        elif op == "4":
            dest = BASE_DIR / f"log_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            if LOG_FILE.exists():
                import shutil
                shutil.copy(LOG_FILE, dest)
                print(f"  [OK] Exportado para: {dest}")
            else:
                print("  [X] Nenhum log encontrado.")

        elif op == "5":
            if not CAMERA_AVAILABLE:
                print("  [X] opencv nao disponivel. Instale: pip install opencv-python")
            else:
                cfg = registrar_face_referencia(cfg)
                salvar_config(cfg)

        elif op == "6":
            print("\n  [BYE] Encerrando monitor. Ate logo!\n")
            break


# --- Entry point ---

def main():
    criar_diretorios()
    cfg = carregar_config()

    # Primeiro uso: configurar senha
    if not cfg.get("senha_hash"):
        cfg = configurar_sistema()

    # Loop de autenticacao
    while True:
        ok = fazer_login(cfg)
        if ok:
            break
        if cfg.get("bloqueado_ate"):
            sys.exit(1)

    menu_principal(cfg)


if __name__ == "__main__":
    main()