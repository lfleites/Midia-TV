# Midia TV

Painel de HTPC para a sala. Abre no navegador, na televisão ou em outro aparelho da mesma rede, e mostra os aplicativos de cada pessoa: ícones, pastas, papel de parede, relógio, clima, volume e um resumo de CPU e memória.

O servidor é um aplicativo Flask. A interface principal escuta na porta **5000**. O gestor de arquivos (File Browser 2.32.0) sobe junto e escuta na porta **8081**.

Este arquivo é a documentação do projeto. Instalação, arranque e operação estão aqui.

## O que o sistema faz

Cada pessoa tem a própria conta. A conta guarda a lista de aplicativos, as pastas, o tamanho dos ícones, o papel de parede, a cidade do clima e quais widgets aparecem na home.

A primeira conta criada vira administradora da máquina. As contas seguintes começam com os nove aplicativos padrão e não copiam a lista de ninguém:

1. Netflix
2. Crunchyroll
3. HBO Max
4. Disney+
5. Prime Video
6. Apple TV
7. Mercado Play
8. Pluto TV
9. YouTube

Esses nove podem ser ocultados. Não podem ser apagados. Qualquer outro atalho é um endereço `http` ou `https`. O toque abre uma nova aba no aparelho que está usando a página. O servidor não executa programa local.

A senha do perfil é opcional. Em branco, a tela de entrada abre o perfil com um toque. Se houver senha, ela tem de 8 a 128 caracteres. O nome tem de 3 a 32 caracteres e aceita letras, números, ponto, `_` e `-`. Sempre fica pelo menos um administrador.

| Tela | Endereço | Para que serve |
| --- | --- | --- |
| Entrada | `/entrar` | Escolhe o perfil. Se ainda não existe conta, cai em `/conta`. |
| Primeira conta | `/conta` | Cria o administrador. Se existirem `config.json` e `data/settings.json`, importa os dois uma vez para essa conta. |
| Nova conta | `/registrar` | Cria uma lista nova, só com os aplicativos padrão. |
| Home | `/` | Ícones, pastas, busca, widgets e, para o administrador na rede local, desligar, reiniciar e atualizar o sistema. |
| Aplicativos | `/admin` | Inclui, edita, oculta, ordena e organiza os atalhos em pastas. |
| Perfis | `/perfis` | Nome, senha, papel de administrador, ícones, widgets, cidade e papel de parede de cada perfil. |
| Aparência | `/settings` | Envia papéis de parede e grava widgets e cidade do perfil que está logado. |
| Monitor | `/monitor/admin/status` | CPU, temperatura, memória, disco, rede e teste de velocidade. Só na rede local. |
| Gestor de arquivos | `/filebrowser_manager` | Abre o File Browser na porta 8081. Só na rede local. |

Os papéis de parede ficam em `static/uploads/wallpapers/`. O ícone servido pelo aplicativo é `static/favicon.gif`.

O botão **Atualizar** da home, no Linux, abre um terminal com `sudo apt update && sudo apt upgrade -y`. Ele atualiza o sistema operacional. No Windows esse botão não dispara comando.

Desligar, reiniciar, atualizar, mudar o volume, o monitor e a página do gestor de arquivos só respondem para quem está logado e em endereço de rede local (localhost ou IP privado). Desligar, reiniciar e atualizar exigem também o administrador da máquina.

## Módulos

O carregamento só aceita três pastas dentro de `modules/`:

| Pasta | Nome na tela | Função |
| --- | --- | --- |
| `filebrowser` | Gestor de Arquivos | Sobe o binário do File Browser e aplica a política de pastas. |
| `settings` | Aparência | Papel de parede, widgets e cidade. |
| `system_monitor` | Status do Sistema | Medidores e teste de velocidade. |

Outra pasta em `modules/` é ignorada, mesmo que tenha `__init__.py`.

O File Browser usa o binário que já vem no repositório:

- Linux: `modules/filebrowser/bin/linux/filebrowser`
- Windows: `modules/filebrowser/bin/win/filebrowser.exe`

Os dois são o File Browser 2.32.0, licença Apache 2.0. A licença está ao lado de cada binário.

Na subida, o aplicativo grava esta política no banco `data/filebrowser.db`:

- cadastro público desligado
- execução de comando desligada
- raiz do gestor = pasta do projeto
- o usuário `admin` vê a pasta do projeto
- qualquer outro usuário fica em `users/<nome>/`

## O que fica fora do Git

Estes arquivos são desta instalação. O `.gitignore` já os deixa de fora. Não copie de uma máquina para o repositório:

| Caminho | Conteúdo |
| --- | --- |
| `venv/` | Ambiente Python local. |
| `data/midia.db` | Contas, senhas, listas e preferências. Permissão `600`. |
| `data/filebrowser.db` | Usuários e chave de sessão do gestor de arquivos. |
| `data/flask_secret_key` | Chave de sessão do Flask, criada na primeira execução. Permissão `600`. |
| `data/settings.json` | Preferências antigas. A primeira conta importa este arquivo uma vez, se ele existir. |
| `config.json` | Lista antiga de aplicativos. A primeira conta importa uma vez. O aplicativo não regrava este arquivo. |
| `users/` | Arquivos de cada pessoa no gestor. |

Uma instalação nova não precisa desses arquivos. O banco de contas nasce vazio e a chave do Flask é gerada sozinha.

## Requisitos

- Python 3.11 ou mais novo. O ambiente de referência usa Python 3.13.
- No Linux, `alsa-utils` e um servidor de som compatível com PulseAudio. O controle de volume chama `amixer -D pulse`.
- No Windows, o volume usa a API do sistema pelos pacotes `pycaw` e `comtypes`, que já estão no `requirements.txt`.

Portas usadas na rede local:

| Porta | Serviço |
| --- | --- |
| 5000/tcp | Interface Flask |
| 8081/tcp | File Browser |

O clima consulta a API pública do Open-Meteo por HTTPS. Não é preciso abrir porta de DNS.

Os scripts deste repositório usam um caminho fixo:

- Linux: `/opt/midia_tv`
- Windows: `C:\midia_tv`

Coloque o projeto nesses caminhos, ou ajuste `start_midiatv.sh`, `run_app.bat`, `start_hidden.vbs`, `update_silent.bat` e o `Exec` do atalho de sessão.

## Instalação no Linux

Vale para Ubuntu e Debian. A diferença entre os dois está só na inicialização automática, na seção seguinte.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip alsa-utils
sudo mkdir -p /opt/midia_tv
sudo chown "$USER":"$USER" /opt/midia_tv
```

Copie o conteúdo deste repositório para `/opt/midia_tv` e crie o ambiente:

```bash
cd /opt/midia_tv
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
chmod +x start_midiatv.sh modules/filebrowser/bin/linux/filebrowser
```

### Som

O widget de volume lê e grava o controle `Master` do dispositivo Pulse (`amixer -D pulse`).

- No **Ubuntu** o desktop já entrega esse dispositivo pelo PipeWire ou pelo PulseAudio. O pacote `alsa-utils` basta.
- No **Debian** instale também a compatibilidade com Pulse, se `amixer -D pulse` responder que o dispositivo não existe:

```bash
sudo apt install -y pipewire-pulse
```

Sem esse dispositivo o widget permanece em 50 e o servidor registra `Volume indisponível`. O restante do painel continua funcionando.

### Firewall

- No **Ubuntu** o UFW costuma estar ativo. Libere as duas portas:

```bash
sudo ufw allow 5000/tcp
sudo ufw allow 8081/tcp
sudo ufw reload
```

- No **Debian** uma instalação padrão não traz UFW. Confira com `sudo ufw status`. Se o comando não existir, ou se o estado for `inactive`, não há regra para criar. Se o UFW estiver ativo, use os mesmos dois `ufw allow` do Ubuntu.

### Banco do gestor de arquivos

Faça isto uma vez, antes da primeira subida, para o usuário `admin` nascer com uma senha escolhida por você. Troque a senha do exemplo.

```bash
cd /opt/midia_tv
mkdir -p data users
./modules/filebrowser/bin/linux/filebrowser config init \
  -d data/filebrowser.db \
  -r /opt/midia_tv \
  --address 0.0.0.0 \
  -p 8081 \
  --signup=false \
  --disable-exec \
  --scope /users \
  --perm.admin=false \
  --perm.execute=false \
  --perm.share=false

./modules/filebrowser/bin/linux/filebrowser users add admin 'escolha-uma-senha' \
  -d data/filebrowser.db \
  --scope . \
  --perm.admin \
  --perm.execute=false \
  --perm.share=false
```

Se pular este passo, a primeira execução cria sozinha o usuário `admin` com a senha `admin`. Na subida seguinte o aplicativo aperta a política de pastas. Troque essa senha de qualquer forma:

```bash
./modules/filebrowser/bin/linux/filebrowser users update admin \
  -d data/filebrowser.db \
  --password 'escolha-uma-senha'
```

## Inicialização automática no Linux

Os dois sistemas sobem o Midia TV dentro da sessão gráfica de quem faz login, pelo systemd do usuário. O arquivo é sempre:

`~/.config/autostart/midiatv.desktop`

O gerador `systemd-xdg-autostart-generator` transforma esse arquivo na unit `app-midiatv@autostart.service`. O arquivo precisa ser modo `644`. Se estiver executável, o gerador avisa e segue mesmo assim.

O serviço só existe depois que a sessão gráfica sobe. Por isso os comandos `systemctl --user` rodam no usuário que entrou na área de trabalho, sem `sudo`.

### Ubuntu

No Ubuntu o atalho chama `start_midiatv.sh`. O script espera 5 segundos, para a interface gráfica e o som terminarem de subir, e então inicia o Python do `venv`.

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/midiatv.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=Midia TV HTPC
Exec=/opt/midia_tv/start_midiatv.sh
WorkingDirectory=/opt/midia_tv
X-GNOME-Autostart-enabled=true
NoDisplay=true
StartupNotify=false
Terminal=false
EOF
chmod 644 ~/.config/autostart/midiatv.desktop
```

Saia da sessão e entre de novo, ou dispare agora:

```bash
systemctl --user daemon-reload
systemctl --user restart app-midiatv@autostart.service
```

Na primeira vez, se a unit ainda não tiver sido gerada, o login gráfico cria. Confira com:

```bash
systemctl --user status app-midiatv@autostart.service
```

### Debian

No Debian o atalho chama o Python do `venv` direto. A unit gerada já espera `graphical-session.target`, então o script de 5 segundos não entra no arranque.

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/midiatv.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=MidiaTV Server
Exec=/opt/midia_tv/venv/bin/python3 /opt/midia_tv/app.py
WorkingDirectory=/opt/midia_tv
X-GNOME-Autostart-enabled=true
NoDisplay=true
StartupNotify=false
Terminal=false
EOF
chmod 644 ~/.config/autostart/midiatv.desktop
```

Reinicie só o Midia TV, sem encerrar a sessão gráfica:

```bash
systemctl --user restart app-midiatv@autostart.service
```

No Debian pode existir também a unit de sistema `/etc/systemd/system/midiatv.service` (`WantedBy=graphical.target`, com `DISPLAY` e `XAUTHORITY`). Ela fica **desabilitada**. O arranque usado é só o atalho da sessão. Habilitar a unit de sistema abre um segundo processo na porta 5000.

Se essa unit já estiver instalada de um guia antigo, deixe-a assim:

```bash
sudo systemctl disable --now midiatv.service
systemctl --user restart app-midiatv@autostart.service
```

### Comandos do dia a dia no Linux

| Ação | Comando |
| --- | --- |
| Reiniciar o painel | `systemctl --user restart app-midiatv@autostart.service` |
| Parar o painel e o File Browser | `systemctl --user stop app-midiatv@autostart.service` |
| Ver se está no ar | `systemctl --user status app-midiatv@autostart.service` |
| Acompanhar o log | `journalctl --user -u app-midiatv@autostart.service -f` |
| Subir na mão, nesta sessão | `cd /opt/midia_tv && source venv/bin/activate && python3 app.py` |

Parar a unit do usuário encerra o Python e o File Browser que nasceu dentro dela. Um `python3 app.py` solto no terminal é outro processo: encerre com Ctrl+C.

## Instalação no Windows

1. Instale Python 3.11 ou mais novo em [python.org](https://www.python.org/downloads/windows/). No instalador, marque **Add python.exe to PATH**.
2. Copie este repositório para `C:\midia_tv`.
3. No Prompt de Comando:

```bat
cd /d C:\midia_tv
py -3 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Crie o banco do gestor uma vez. Troque a senha:

```bat
cd /d C:\midia_tv
mkdir data users
modules\filebrowser\bin\win\filebrowser.exe config init -d data\filebrowser.db -r C:\midia_tv --address 0.0.0.0 -p 8081 --signup=false --disable-exec --scope /users --perm.admin=false --perm.execute=false --perm.share=false
modules\filebrowser\bin\win\filebrowser.exe users add admin escolha-uma-senha -d data\filebrowser.db --scope . --perm.admin --perm.execute=false --perm.share=false
```

5. Na primeira execução o Windows pergunta se o Python e o File Browser podem usar a rede. Aceite nas redes privadas, para as portas 5000 e 8081.

6. Para testar: `run_app.bat`, ou com a janela escondida: `start_hidden.vbs`. Abra `http://127.0.0.1:5000`.

### Inicialização automática no Windows

1. Pressione `Win + R`, digite `shell:startup` e confirme.
2. Crie nessa pasta um atalho para `C:\midia_tv\start_hidden.vbs`.

No próximo login o `start_hidden.vbs` chama `run_app.bat` sem mostrar janela. O `run_app.bat` entra em `C:\midia_tv`, ativa o `venv` e roda `python app.py`.

`update_silent.bat` reinstala o `requirements.txt`, encerra o Python e sobe de novo pelo VBS. `reiniciar_sistema.bat` faz o mesmo com a janela visível.

Os dois `.bat` usam `taskkill /f /im python.exe`. Isso encerra **todo** Python da máquina, não só o Midia TV. Para parar só este painel, encerre no Gerenciador de Tarefas o processo `python` cuja linha de comando contém `app.py`, e o `filebrowser.exe` desta pasta.

## Primeiro acesso

Com o serviço no ar, abra `http://IP-DA-MAQUINA:5000` em qualquer navegador da rede. O rodapé da home também mostra `http://nome-do-computador.local:5000`, quando o mDNS da rede resolve esse nome.

Se não houver conta, a tela pede a primeira. Ela fica administradora. A partir daí cada pessoa pode criar a própria lista em `/registrar`, ou um administrador cria perfis em `/perfis`.

Se `config.json` e `data/settings.json` estiverem na pasta na hora dessa primeira conta, os aplicativos e a aparência desses arquivos entram só nela. Contas criadas depois recebem os nove aplicativos padrão. O `config.json` permanece como cópia antiga. O aplicativo não escreve nele.

## Desenvolvimento

Para testar o Flask sem mexer no banco e no File Browser que estão no ar, defina as variáveis **antes** de importar `app`:

```bash
export MIDIA_TV_SKIP_FILEBROWSER=1
export MIDIA_DB=/tmp/midia-teste.db
export MIDIA_CONFIG=/tmp/midia-teste-config.json
export MIDIA_SETTINGS=/tmp/midia-teste-settings.json
```

Sem isso, importar `app` cria `data/midia.db` e o módulo do File Browser tenta reaplicar a política no banco real.

O servidor de desenvolvimento sobe com `debug` desligado:

```python
app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
```

## Estrutura

```
app.py                  rotas, sessão, home, admin, perfis, clima, volume e energia
core/banco.py           SQLite das contas, listas e preferências
core/security.py        rede local e CSRF
core/volume_control.py  volume no Windows (pycaw) e no Linux (amixer -D pulse)
modules/filebrowser/    gestor de arquivos
modules/settings/       aparência
modules/system_monitor/ medidores
templates/              home, admin, contas e perfis
static/                 CSS, JavaScript, favicon e papéis de parede
requirements.txt        dependências Python
start_midiatv.sh        arranque usado pelo autostart do Ubuntu
run_app.bat             arranque visível no Windows
start_hidden.vbs        arranque sem janela no Windows
```
