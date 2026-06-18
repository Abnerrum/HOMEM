# 🔐 Monitor de Segurança — Python

Sistema de vigilância de acesso para o seu computador.

---

## O que faz

| Recurso | Descrição |
|---|---|
| 🕐 **Horário de acesso** | Registra data/hora de cada tentativa |
| 🌐 **IP e rede** | Captura IP local e todas as interfaces |
| ❌ **Tentativas erradas** | Bloqueia após 3 falhas por 5 minutos |
| 📸 **Foto ao logar** | Tira foto pela webcam em cada tentativa |

---

## Instalação das dependências

```bash
pip install opencv-python psutil
```

---

## Como usar

### 1. Iniciar o monitor (login com senha)
```bash
python monitor.py
```
- Na **primeira vez**, define sua senha e nome de usuário  
- Nas vezes seguintes, exige a senha para entrar  
- Registra foto, IP e horário de cada tentativa  

### 2. Ver relatório bonito no navegador
```bash
python relatorio.py
```

---

## Estrutura de arquivos

```
security_monitor/
├── monitor.py          ← Script principal (login + menu)
├── relatorio.py        ← Gera relatório HTML no navegador
├── config.json         ← Senha (hash SHA-256) e configurações
├── logs/
│   └── acessos.json    ← Histórico de todos os eventos
└── fotos/
    └── *.jpg           ← Fotos capturadas no login
```

---

## Fluxo de segurança

```
Alguém abre o monitor
       ↓
📸 Webcam tira foto
       ↓
🔑 Digita senha
       ↓
    Correta? ──✅── Acesso liberado (log OK)
       │
       ❌
       ↓
Tentativa +1 (log FALHA + foto)
       ↓
  3 falhas? ──✅── 🚫 Bloqueio 5 min (log BLOQUEIO)
```

---

## Importante

- A senha é armazenada como **hash SHA-256** (nunca em texto puro)  
- Para colocar para **rodar automaticamente ao ligar o PC**, veja abaixo  

### Windows — inicialização automática
1. Pressione `Win + R`, digite `shell:startup`  
2. Crie um atalho apontando para `python caminho\monitor.py`  

### Linux/Mac — inicialização automática
Adicione ao `~/.bashrc` ou crie um serviço systemd:
```bash
python3 /caminho/para/monitor.py
```
