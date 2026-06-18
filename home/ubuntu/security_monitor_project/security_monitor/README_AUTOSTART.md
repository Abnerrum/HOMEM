# Monitor de Seguranca - Inicializacao Automatica

Este pacote contem tudo para o monitor rodar **automaticamente ao ligar o PC**.

---

## WINDOWS (Recomendado: Metodo 1 - Servico)

### Metodo 1: Servico Windows (Roda sem logar, sempre ativo)

1. Copie **todos os arquivos** (`monitor.py`, `instalar_servico_windows.bat`, `nssm.exe`) para a pasta do projeto
2. Clique com **botao direito** em `instalar_servico_windows.bat` > **"Executar como administrador"**
3. Pronto! O servico vai rodar:
   - Ao ligar o PC (antes de logar)
   - Sempre em background
   - Reinicia automaticamente se travar

**Para verificar:**
```cmd
sc query MonitorSeguranca
```

**Para parar:**
```cmd
net stop MonitorSeguranca
```

**Para desinstalar:**
```cmd
nssm.exe remove MonitorSeguranca confirm
```

---

### Metodo 2: Pasta de Inicializacao (Mais simples, roda ao logar)

1. Copie **todos os arquivos** para a pasta do projeto
2. Clique com **botao direito** em `instalar_startup_windows.vbs` > **"Abrir com Microsoft Windows Based Script Host"**
3. Pronto! O monitor inicia toda vez que voce logar no Windows.

**Para remover:** Delete o atalho em:
```
%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\MonitorSeguranca.lnk
```

---

## LINUX / MAC

1. Copie **todos os arquivos** para `~/security_monitor/`
2. Abra terminal na pasta e execute:
```bash
sudo bash instalar_linux.sh
```
3. Pronto! O servico SystemD vai rodar automaticamente.

**Comandos uteis:**
```bash
sudo systemctl status monitor-seguranca    # Ver status
sudo systemctl stop monitor-seguranca      # Parar
sudo systemctl start monitor-seguranca     # Iniciar
sudo systemctl restart monitor-seguranca   # Reiniciar
sudo journalctl -u monitor-seguranca -f    # Ver logs em tempo real
```

---

## IMPORTANTE

- A senha do monitor e configurada na **primeira execucao**
- Os logs ficam em: `logs/acessos.json`
- As fotos ficam em: `fotos/`
- Para ver o relatorio HTML: `python relatorio.py`
