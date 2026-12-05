# TARS

**Da voz à ação.** Ditado por voz, transcrição do áudio do computador, reuniões e criação de issues.

[GitHub](https://github.com/vateiixeira/tars) · [Licença MIT](LICENSE)

Ditado por voz em qualquer janela: **segure Ctrl + Win (Super), fale e solte**. O texto
transcrito pelo Whisper (faster-whisper `large-v3-turbo`, na GPU) é colado onde
está o cursor.

Feito para GNOME (Wayland ou X11): o teclado é lido via evdev (o usuário precisa estar no
grupo `input`) e a colagem copia o texto com `wl-copy` (Wayland) ou `xclip` (X11, com `xsel`
como alternativa) e simula o atalho de colar com o `ydotool` (serviço `ydotool.service`).

## Estado do projeto

Primeira versão pública, destinada a **Linux com GNOME (Wayland ou X11), PipeWire e GPU NVIDIA**.
O reconhecimento usa CUDA; CPU, macOS e Windows ainda não são suportados pelo backend atual.
Whisper e separação de falantes rodam localmente. Resumos e criação de issues usam o Claude Code
(opcional) e podem enviar a transcrição para esse serviço e os campos aprovados para o MCP.

## Releases

As versões são publicadas na [página de releases](https://github.com/vateiixeira/tars/releases).
O pacote Linux x86_64 inclui o app compilado e o backend Python, acompanhado de checksum SHA-256.
Veja [como instalar o pacote](docs/INSTALL_RELEASE.md) e o [fluxo para publicar versões](docs/RELEASING.md).

## Instalação a partir do código

Pré-requisitos: Python 3.12+, [uv](https://docs.astral.sh/uv/getting-started/installation/),
Node.js 24+, pnpm 12.6.0, Rust estável e driver NVIDIA compatível com CUDA 12.8.
O primeiro uso baixa os modelos; reserve espaço em disco e VRAM para eles. As bibliotecas CUDA
Python são instaladas pelo uv, e `run-backend.sh` configura seus caminhos.

Em Ubuntu 24.04, instale as ferramentas de áudio, teclado e compilação:

```bash
sudo apt update
sudo apt install build-essential python3-dev pkg-config ffmpeg pipewire-bin wl-clipboard xclip ydotool libnotify-bin espeak-ng \
  libwebkit2gtk-4.1-dev libxdo-dev libssl-dev librsvg2-dev libayatana-appindicator3-dev
```

Confira também os [pré-requisitos oficiais do Tauri](https://v2.tauri.app/start/prerequisites/)
para a sua distribuição. O `ydotoold` precisa estar em execução e ter permissão para escrever em
`/dev/uinput`; os atalhos globais precisam de leitura dos dispositivos `/dev/input/event*`.
Em distribuições que usam o grupo `input`, adicione seu usuário e entre novamente na sessão:

```bash
sudo usermod -aG input "$USER"
```

Esse grupo permite ler os eventos do teclado. Verifique a regra de permissões de `/dev/uinput`
da sua distribuição. Quando o pacote fornece a unidade de usuário, ative o daemon com
`systemctl --user enable --now ydotool.service`; em outras distribuições siga a instalação do
[ydotool](https://github.com/ReimuNotMoe/ydotool).

Clone e compile o projeto:

```bash
git clone https://github.com/vateiixeira/tars.git
cd tars
uv sync --frozen --group dev --extra pyannote
cd app
pnpm install --frozen-lockfile
pnpm tauri build --no-bundle
cd ..
```

Para testar sem instalar lançadores, rode `./run-backend.sh` em um terminal e abra
`./app/src-tauri/target/release/whisper-ditado-app` em outro. Para instalar o serviço de usuário e
adicionar TARS ao menu de aplicativos, usando o caminho real do clone:

```bash
python3 scripts/install_user.py --dry-run
python3 scripts/install_user.py --enable --start
```

Não execute o instalador com sudo. Os nomes internos `whisper-ditado`, os serviços e os caminhos
de dados foram mantidos para compatibilidade com instalações existentes. Os arquivos `.service`
e `.desktop` da raiz são modelos; o instalador substitui `@PROJECT_ROOT@` pelo caminho do clone.
A pasta do clone deve permanecer no mesmo lugar depois da instalação.

Resumos e criação de issues exigem o [Claude Code](https://code.claude.com/docs/en/setup)
instalado e autenticado. A separação de falantes funciona sem configuração; o pyannote, com token do
Hugging Face, é opcional (veja abaixo).

## Atualizando

O app avisa no rodapé quando há uma versão nova. Para atualizar um clone git, rode na pasta
do projeto:

```bash
python3 scripts/update.py
```

O script leva o clone à última release, para o serviço de usuário (ditado e reuniões ficam
fora do ar por alguns minutos), sincroniza as dependências Python e do app, recompila o app e
sobe o serviço de novo. Depois, feche e reabra o app. Os extras já instalados (como o pyannote)
são mantidos.

Ele recusa atualizar, sem mexer em nada, se houver arquivos rastreados alterados ou uma reunião
gravando ou processando, ou se o backend estiver rodando fora do systemd (`./run-backend.sh`).
Se algum passo falhar, o serviço é religado e basta corrigir o problema e rodar o comando de
novo: ele continua de onde parou.

Depois de atualizar, o clone fica numa tag (HEAD destacado, sem branch); `git checkout main`
volta para a branch.

Se o app ou o serviço não estiverem na versão do código (por exemplo, depois de um `git pull`
sem recompilar nem reiniciar), o comando acima já detecta o serviço desatualizado e refaz a
instalação. Para refazer sempre, mesmo sem release nova, use:

```bash
python3 scripts/update.py --force
```

O `--force` sincroniza as dependências, recompila o app e reinicia o serviço com o código que
já está no clone, sem trocar de versão. Se algum passo falhar, rode-o de novo.

Quem está numa versão 0.2.0 ou anterior ainda não tem o script. Na primeira vez, traga a
última release e rode o script já nela (troque `vX.Y.Z` pela tag da última release, listada em
[Releases](https://github.com/vateiixeira/tars/releases)):

```bash
git fetch --tags && git checkout vX.Y.Z && python3 scripts/update.py --force
```

Quem instalou pelo pacote `.tar.gz` não tem clone git; siga
[docs/INSTALL_RELEASE.md](docs/INSTALL_RELEASE.md).

## Desenvolvimento

Veja [CONTRIBUTING.md](CONTRIBUTING.md) para executar testes e enviar mudanças.
O [CI](https://github.com/vateiixeira/tars/actions) verifica backend, interface e Rust;
os testes com modelos reais na GPU são executados separadamente.

## Uso

- Segure **Ctrl + Win** (qualquer lado, em qualquer ordem), fale e solte. O ícone de microfone do GNOME aparece enquanto grava.
- Soltar qualquer uma das duas encerra a gravação.
- Se você apertar outra tecla durante a combinação (ex.: Ctrl+Win+Seta), a gravação é descartada.
- Gravações com menos de 0,4 s são ignoradas.
- Se preferir não segurar, escolha **Pressionar para ligar e desligar** em
  **Configurações → Ditado → Modo do atalho do microfone** (`key_mode` / `DITADO_KEY_MODE=toggle`):
  pressione a combinação uma vez para começar e de novo para transcrever e colar. Digitar no meio
  não encerra a gravação; outra tecla junto com a pressionada que liga a descarta. A duração
  máxima continua valendo: depois do corte automático, a próxima pressionada começa outra gravação.

## Serviço

O ditado roda no backend novo (`whisper-ditado-backend.service`), que também grava reuniões e
serve a API local do app.

```bash
systemctl --user status whisper-ditado-backend      # estado
journalctl --user -u whisper-ditado-backend -f      # logs
systemctl --user restart whisper-ditado-backend     # reiniciar
systemctl --user disable --now whisper-ditado-backend  # desligar
```

Rodar manualmente (para depurar): `./run-backend.sh` (com o serviço parado).

Ao iniciar, o log informa a sessão usada para colar (`Colagem pelo clipboard da sessão wayland`
ou `x11`). Se aparecer o aviso de que o ditado não vai conseguir colar, o serviço subiu sem as
variáveis da sessão gráfica. No X11 ele precisa de `DISPLAY` e `XAUTHORITY`; importe-as e
reinicie:

```bash
systemctl --user import-environment WAYLAND_DISPLAY DISPLAY XAUTHORITY
systemctl --user restart whisper-ditado-backend
```

### Daemon legado

`ditado.py` e `run.sh` continuam disponíveis para compatibilidade. Use apenas um processo de ditado
por vez. As unidades `.service` da raiz são modelos; o instalador configura o backend atual.

## Configuração

As configurações do ditado ficam no app (Configurações → Ditado). As variáveis de ambiente abaixo,
definidas como `Environment=` no `whisper-ditado-backend.service`, valem como padrão:

| Variável | Padrão | Descrição |
|---|---|---|
| `DITADO_KEY` | `ctrl+super` | Combinação do atalho do microfone: apelidos `ctrl`, `super`/`win`, `alt`, `shift` (qualquer lado) ou nomes do evdev, unidos por `+` (ex.: `KEY_RIGHTCTRL`, `alt+KEY_SPACE`) |
| `DITADO_KEY_MODE` | `hold` | Modo do atalho do microfone: `hold` (segurar para falar) ou `toggle` (pressionar liga, pressionar de novo encerra) |
| `DITADO_LANG` | `pt` | Idioma; vazio = detecção automática |
| `DITADO_MODEL` | `large-v3-turbo` | Modelo do faster-whisper (`large-v3`, `medium`...) |
| `DITADO_COMPUTE_TYPE` | `float16` | Precisão na GPU (`int8_float16` usa menos VRAM) |
| `DITADO_PASTE` | `shift+insert` | Atalho de colar: `shift+insert`, `ctrl+v` ou `ctrl+shift+v` |
| `DITADO_PROMPT` | frase em pt-BR com termos em inglês | Prompt inicial: ensina o estilo (pontuação, termos técnicos escritos em inglês); vazio desativa |
| `DITADO_TRAILING_SPACE` | `1` | Adiciona espaço no fim, para ditados seguidos não grudarem |
| `DITADO_MIN_SEC` / `DITADO_MAX_SEC` | `0.4` / `300` | Duração mínima e máxima da gravação |
| `DITADO_IGNORE_DEVICES` | `ydotoold` | Dispositivos ignorados (por nome, separados por vírgula) |
| `DITADO_DEBUG` | `0` | `1` mostra o texto transcrito nos logs |
| `DITADO_MEETING_MODEL_IDLE_SEC` | `120` | Segundos sem reunião/processamento antes de liberar os modelos de reunião; `0` mantém carregados |
| `DITADO_PRINT_MODE` | `off` | Prints de tela nas reuniões: `off`, `flameshot` ou `native` (veja [Prints de tela](#prints-de-tela)) |
| `DITADO_PRINT_FOLDER` | vazio (pasta de Imagens) | Pasta lida no modo `flameshot`; caminho absoluto |
| `DITADO_PRINT_KEY` | `ctrl+alt+KEY_P` | Atalho do print no modo `native`, no mesmo formato de `DITADO_KEY`; deve ser diferente dos atalhos de ditado |
| `DITADO_PRINT_MONITOR` | vazio | Monitor em que o print `native` é recortado, no formato `fabricante\|modelo\|série\|porta` (o `id` de `GET /api/monitors`); vazio captura todos os monitores |

`shift+insert` é o padrão porque cola em apps GTK, Chrome/Electron e terminais VTE
(o texto também é copiado para a seleção primária).

Em **Configurações → Whisper**, o modelo e a precisão valem para ditado e reuniões:

- **Large v3 Turbo** (`large-v3-turbo`, padrão recomendado): equilíbrio entre qualidade e velocidade.
- **Large v3** (`large-v3`): modelo completo, mais pesado e lento.
- **Medium** (`medium`): tamanho intermediário; pode ser mais lento que o Turbo.
- **Small** (`small`): menor uso de memória, com maior chance de erros em nomes e termos técnicos.
- **Precisão padrão** (`float16`) ou **menor uso de memória** (`int8_float16`). O consumo e a
  velocidade dependem do hardware e do áudio; não são estimativas de memória total do backend.

As opções são multilíngues, adequadas para português. As recomendações seguem as referências do
[Whisper](https://github.com/openai/whisper#available-models-and-languages) e do
[faster-whisper](https://github.com/SYSTRAN/faster-whisper#usage). O primeiro uso de um modelo pode
exigir download. O ditado começa a capturar áudio ao pressionar o atalho e aquece o Whisper em um
processo separado enquanto você fala. Após cinco minutos sem gravação, transcrição ou colagem
de ditado, esse processo é encerrado e libera sua RAM e VRAM. A primeira colagem após a pausa pode
levar alguns segundos a mais. Se você mudar o modelo enquanto ele está carregado, o anterior
continua disponível até o novo ficar pronto. Reuniões em andamento mantêm o modelo atual até o backend ficar ocioso.

Em **Configurações → Reuniões → Liberar memória dos modelos de reunião**, escolha o prazo de
inatividade (padrão: 2 minutos) ou mantenha os modelos carregados. A manutenção verifica a cada
5 segundos, sem descarregar durante gravação ou processamento. A liberação dos modelos de reunião é
independente do prazo do ditado. A próxima reunião começa a gravar imediatamente e recarrega
o transcritor em segundo plano. A separação de vozes recarrega seu modelo ao finalizar.

## Termos em inglês

Os dois arquivos são relidos a cada ditado, então não é preciso reiniciar depois de editar.
No backend atual eles ficam na pasta `config/` deste repositório e podem ser editados pelo app.
As variáveis `DITADO_VOCAB` e `DITADO_SUBS` só são usadas pelo daemon antigo (`ditado.py`).

- **`config/vocabulario.txt`**: um termo por linha, escrito como deve sair
  (`pull request`, `Django`, `NFSe`). Ele é passado ao Whisper como `hotwords`, o que puxa o
  reconhecimento para esses termos. A ordem é a prioridade: o limite é de ~220 tokens (o log
  mostra quantos você está usando), e o que passar disso no fim da lista é ignorado.
- **`config/substituicoes.txt`**: correções depois da transcrição, uma por linha
  (`errado => certo`). Troca a expressão inteira, sem diferenciar maiúsculas, numa passada só (as trocas
  não se encadeiam). Um destino vazio (`né =>`) remove a palavra. Use para o que o modelo
  insiste em errar mesmo com o vocabulário.

Se o vocabulário fizer o Whisper entrar em loop ("revisado, revisado, revisado..."), o daemon
detecta e transcreve de novo, bloqueando repetições.

## Avaliador de ditado

Em **Configurações → Ditado → Avaliador de ditado**, ligue a coleta de exemplos. Vem desligada
por padrão; também pode ser configurada com `DITADO_DICTATION_EVALUATION_ENABLED=1` ou
`PUT /api/settings` com `{"dictation_evaluation_enabled": true}`. Não precisa reiniciar para
ligar/desligar pelo app. A opção vale para as próximas gravações; desligar antes de soltar o
atalho também impede que aquela gravação seja coletada.

O ditado continua transcrevendo e colando normalmente. Depois da tentativa de colagem, uma
fila separada salva **todos os ditados válidos**, tanto os acertos quanto os possíveis erros,
incluindo transcrições vazias e falhas de transcrição/colagem. Gravações canceladas ou abaixo
da duração mínima continuam descartadas. Falhas de disco ou fila cheia são registradas nos
logs e não interrompem a colagem.

Os exemplos ficam em `$XDG_DATA_HOME/whisper-ditado/dictation-samples/<id>/` (padrão
`~/.local/share/whisper-ditado/dictation-samples/<id>/`):

- `audio.wav`: áudio original, mono, PCM 16 bits, 16 kHz, sem redução de ruído;
- `sample.json`: texto produzido, horário, duração, sucesso da colagem, eventual erro e
  configuração do transcritor, vocabulário e substituições usados;
- o índice e as avaliações ficam na tabela `dictation_samples` do `ditado.db` existente.

Pastas são privadas (0700), arquivos 0600. Desligar a coleta preserva os exemplos existentes;
não há exclusão automática. A coleta **não envia áudio para serviços externos**.

### Comparação em lote com um modelo que escuta áudio

A ferramenta usa a [entrada de áudio do Gemini](https://ai.google.dev/gemini-api/docs/audio)
para obter uma transcrição independente, sem mostrar ao avaliador o texto do Whisper.
Depois compara as palavras, ignorando pontuação e caixa, e salva a referência, as diferenças,
as dúvidas e a identificação do modelo. Isso reúne evidências para ajustar vocabulário,
substituições ou o reconhecimento; nenhuma correção é aplicada automaticamente.

Na raiz do projeto:

```bash
# Somente operações locais, sem chave nem acesso à rede:
.venv/bin/python -m whisper_ditado.evaluation report
.venv/bin/python -m whisper_ditado.evaluation export > /caminho/privado/ditados.jsonl

# Defina GEMINI_API_KEY no ambiente antes de executar.
# Este comando envia até 20 áudios pendentes ao serviço Gemini, sujeito à cota/cobrança da API:
.venv/bin/python -m whisper_ditado.evaluation evaluate --limit 20

# Para escolher outro modelo que aceite áudio e saída JSON:
.venv/bin/python -m whisper_ditado.evaluation evaluate --limit 10 --model gemini-2.5-flash
```

O modelo padrão é `gemini-2.5-flash`. Cada resultado é salvo antes de passar ao próximo áudio;
uma nova execução continua pelos pendentes. Falhas de rede/API mantêm o exemplo pendente.
O export inclui os caminhos dos WAVs e os resultados em JSONL, permitindo análise posterior.
O relatório separa concordâncias, divergências e casos incertos e agrupa diferenças recorrentes.

**A avaliação por IA é uma estimativa sujeita a revisão humana**, não uma medida de acurácia
real. O modelo também pode errar. Os originais permanecem preservados para conferir e comparar
melhorias futuras; o banco não treina nem modifica o Whisper automaticamente.

## Backend

O processo em `src/whisper_ditado/` reúne o ditado, a gravação de reuniões (microfone + áudio do
PC, transcrição, separação de falantes, resumo pelo Claude) e uma API local para o app desktop.

```bash
./run-backend.sh                          # ditado + reuniões + API em 127.0.0.1:47321
./run-backend.sh --port 47399             # outra porta
./run-backend.sh --no-dictation           # só reuniões/API (não disputa o teclado com o serviço atual)
```

Não rode duas instâncias com o ditado ligado (o serviço e uma manual, ou o backend e o
`whisper-ditado.service` antigo): todas leem o teclado e colam o texto mais de uma vez. Para testar
ao lado do serviço, use `--no-dictation` e outra porta.

- **Dados** em `$XDG_DATA_HOME/whisper-ditado` (padrão `~/.local/share/whisper-ditado`, modo 0700):
  `ditado.db` (reuniões, falantes, vozes, configurações), `meetings/<id>/` (áudio `mic.opus` e
  `pc.opus`) e `api.json`.
- **`api.json`** guarda `{"port", "token", "pid"}` (modo 0600). O token é novo a cada início e vai em
  `Authorization: Bearer <token>` (no WebSocket `/api/events`, em `?token=`). O arquivo é removido ao
  encerrar normalmente (SIGTERM/Ctrl+C); depois de um `kill -9` ele fica velho, então confira o `pid`.
  O log de acesso do servidor fica desligado para o token nunca aparecer nos logs.
- **Encerrar** (SIGTERM/Ctrl+C) fecha a gravação em andamento. Se a reunião ainda estiver sendo
  finalizada, ela termina no próximo início. Uma queda (`kill -9`, falta de energia) também é
  recuperada: ao subir, o backend finaliza as reuniões que ficaram presas.
- **Excluir uma reunião** fica bloqueado enquanto houver tarefas sendo criadas ou aguardando
  conferência no MCP de issues. Confira as tarefas incertas antes de excluir, para preservar o resultado
  de uma criação que pode já ter sido enviada.
- **Reprocessar** recria a transcrição e os falantes. Os vínculos com vozes cadastradas são
  mantidos pelo trecho de fala, um falante por voz; nomes editados sem voz e mesclagens são refeitos. O app pede confirmação quando já
  existem falantes. Vozes cadastradas, título editado, resumo e sugestões de tarefas são mantidos;
  resumo e levantamento só são refeitos pelos seus botões.
- **Configurações** pela API (`GET/PUT /api/settings`); as variáveis `DITADO_*` acima continuam
  valendo como padrão.

### Separação de falantes

Dois motores separam os falantes de uma reunião:

- **Local (padrão).** Usa o sherpa-onnx na CPU, de graça e sem token. Não precisa de GPU nem de conta.
  Os modelos (segmentação e voz) são baixados uma vez das releases do sherpa-onnx no GitHub, com
  SHA-256 conferido, para `~/.local/share/whisper-ditado/models/sherpa-onnx`. Esse motor nunca baixa
  nada do Hugging Face.
- **pyannote (opcional).** Usa o `pyannote/speaker-diarization-community-1`, um modelo com acesso
  restrito. Exige o extra `pyannote` e um token do Hugging Face.

Nos dois motores, uma verificação adicional de fala evita transformar grupos dominados por
ruído em participantes. Trechos sem evidência suficiente aparecem como **Não identificado**:
o texto e os horários são preservados, mas esse agrupador não conta como uma pessoa nem recebe
sugestões de nomes. O reconhecimento automático usa uma amostra de fala validada e deixa sem
nome as correspondências ambíguas. Vozes de fundo inteligíveis ainda podem ser detectadas como
fala; o filtro não determina sozinho quem estava participando da reunião.

Para escolher o motor, use o seletor em Configurações → Reuniões (vale a partir da próxima reunião
ou reprocessamento) ou `PUT /api/settings` com `{"diarizer": "local"}` ou `{"diarizer": "pyannote"}`.
Cada motor tem seu próprio limiar de reconhecimento de voz nessa mesma tela.

Para usar o pyannote:

1. Instale o extra: `uv sync --frozen --extra pyannote` (num clone de desenvolvimento, acrescente
   `--group dev`). Ele traz `pyannote.audio`, `torch` e `torchaudio`.
2. Entre em <https://huggingface.co/pyannote/speaker-diarization-community-1> logado e aceite os termos de uso.
3. Em <https://huggingface.co/settings/tokens> crie um token do tipo **Read**.
4. Cole o token no app, em Configurações → Reuniões (vale a partir da próxima reunião, sem
   reiniciar). Também dá por `PUT /api/settings` com `{"hf_token": "hf_..."}` ou pela variável de
   ambiente `HF_TOKEN` ao iniciar o backend. Depois do primeiro download o modelo carrega do cache
   local, sem rede. Se o carregamento falhar (por exemplo, termos não aceitos), um token novo é
   tentado já na próxima reunião; com o mesmo token, o backend tenta de novo nas reuniões seguintes
   a cada 5 minutos, sem reiniciar.

Ao atualizar, quem já tinha o token salvo no app continua no pyannote. Quem passa o token só pela
variável de ambiente (`HF_TOKEN` ou `DITADO_HF_TOKEN`) e quer o pyannote precisa escolhê-lo no
seletor, porque a migração só olha o token salvo no app. A variável antiga
`DITADO_VOICE_MATCH_THRESHOLD` passa a valer como limiar do pyannote.

Com o pyannote escolhido, se faltar o token, o extra ou o carregamento falhar, a reunião não fica
sem falantes: o motor local assume e a reunião recebe um alerta (`pyannote_no_token`,
`pyannote_missing_extra` ou `pyannote_failed`). Só quando nenhum motor funciona a reunião fica com um
único falante ("Participantes") e o alerta `no_diarization`.

As vozes cadastradas valem para os dois motores, sem recadastro. Cada voz guarda um embedding por
modelo, e o backend nunca compara embeddings de modelos diferentes: ao usar um motor pela primeira
vez, os embeddings dele são recalculados a partir do áudio das reuniões em que a voz foi vinculada.

## App

App desktop (Tauri + Vue) em `app/`: janela de reuniões e configurações, ícone na bandeja e a pílula
de gravação no canto superior direito. Ele não carrega modelos, só fala com o backend.

```bash
cd app && pnpm install && pnpm tauri build --no-bundle   # gera app/src-tauri/target/release/whisper-ditado-app
cd app && pnpm tauri dev                                  # desenvolvimento
```

- O app abre no login, minimizado na bandeja (`~/.config/autostart/whisper-ditado-app.desktop`), e
  aparece no menu de apps (`~/.local/share/applications/whisper-ditado-app.desktop`). Os dois apontam
  para `app/src-tauri/target/release/whisper-ditado-app`: depois de um `cargo clean`, rode o build de
  novo, senão o app some do login e do menu.
- Fechar a janela só esconde (o app fica na bandeja). Para sair, use "Sair" na bandeja; com uma
  gravação em andamento, ele pede para parar antes.
- Para identificar uma pessoa, clique na etiqueta dela no cabeçalho da reunião. Em **Ouvir esta
  pessoa**, escolha um dos até três trechos de no máximo dez segundos; os controles permitem
  pausar e repetir enquanto você renomeia ou identifica a voz. Fechar o menu interrompe o áudio.
- A pílula roda num segundo processo forçado em XWayland (`GDK_BACKEND=x11`), onde "sempre por cima"
  e "clique atravessa" funcionam no GNOME.
- No Linux com driver NVIDIA carregado, a janela principal inicia com
  `WEBKIT_DISABLE_DMABUF_RENDERER=1` para contornar áreas pretas ou conteúdo que deixa de ser
  redesenhado pelo WebKitGTK. O ajuste acontece antes de iniciar a interface e não é imposto à
  pílula transparente. Um valor explícito dessa variável é respeitado (`0` permite testar o
  caminho original). É uma mitigação para a [incompatibilidade gráfica documentada pelo Tauri](https://tauri.app/es/develop/debug/linux-graphics/),
  com possível custo de desempenho gráfico; não altera o uso da GPU pelo Whisper.
- Com o IBus como método de entrada (`GTK_IM_MODULE=ibus`), o WebKitGTK abre uma janela de
  candidatos vazia, com setas, ao digitar acentos. Por isso o app troca o IBus pelo método simples
  do GTK (`gtk-im-context-simple`), que já trata acentos e teclas mortas. Quem usa um método de
  entrada de fato (chinês, japonês etc.) pode manter o IBus só no TARS com
  `TARS_GTK_IM_MODULE=ibus`; essa variável aceita qualquer valor de `GTK_IM_MODULE`.

## Notas

- O texto ditado substitui o conteúdo do clipboard.
- Se outro aplicativo usar o mesmo atalho, os dois podem disparar juntos.
- As libs CUDA (cuBLAS/cuDNN 9) vêm do pip; o `run-backend.sh` ajusta o `LD_LIBRARY_PATH`.

### Ditado do áudio do computador

Pressione **Ctrl esquerdo + Shift esquerdo** uma vez para começar a capturar a saída de áudio
padrão do PC (a pílula aparece na tela) e pressione de novo para encerrar. O Whisper então
transcreve e cola o texto no campo em foco, como no ditado do microfone (**Ctrl + Super**).
Ao contrário do microfone no modo padrão, não é preciso segurar. A captura só encerra numa pressionada
limpa da combinação: um atalho como Ctrl+Shift+T de outro programa no meio da captura não a desliga.
Se outra tecla entrar junto na pressionada que liga, o trecho é descartado. A duração
máxima do ditado também vale aqui.
O atalho pode ser alterado em **Configurações → Ditado → Atalho do áudio do computador**
(`output_key` / `DITADO_OUTPUT_KEY`). Desligar o ditado pausa ambos os atalhos.
A captura usa o mesmo modelo Whisper, sem criar reunião nem marcar a fala como ditado do microfone.

Ao iniciar o ditado, um sinal curto de 65 ms confirma a captura: um tom para o microfone e
outro, mais agudo, para o áudio do computador. O aviso toca em segundo plano e não carrega modelos.

### Importar uma gravação ou transcrição

O botão **Importar**, no topo da janela ao lado de "Iniciar reunião", traz para o TARS uma reunião
gravada em outro lugar. Escolha o arquivo ou arraste-o para a janela. O arquivo original não é
alterado. Antes de importar, confira o título e o início da reunião (data e hora).

- **Transcrição do Read AI (`.txt`)**, baixada da página da reunião: indique quem é você entre as
  pessoas do arquivo. O TARS lembra esse nome nas próximas importações. A reunião fica pronta na
  hora e segue para o resumo e as tarefas, mas não tem player nem aprende vozes.
- **Vídeo ou áudio** (MP4, MKV, MOV, WebM, MP3, M4A, WAV, OGG, Opus, FLAC, AAC): o áudio passa pela
  mesma transcrição e separação de falantes de uma reunião gravada, usando a GPU. Pode levar alguns
  minutos. Depois, clique na etiqueta da pessoa que é você e escolha **Sou eu**. Para desfazer, use
  **Não sou eu** na etiqueta "Você".

### Prints de tela

Em **Configurações → Reuniões → Prints de tela**, escolha como o TARS guarda imagens da tela
durante uma reunião. Cada print guarda o horário relativo ao início da gravação, para ficar
junto da fala daquele momento. O padrão é **Desligado**.

- **Flameshot**: o TARS não captura nada. Ao finalizar a reunião, ele **copia** para a reunião as
  imagens `.png`, `.jpg` e `.jpeg` da pasta escolhida (sem entrar em subpastas nem ler arquivos
  ocultos) cuja data de modificação cai entre o início e o fim da gravação, mais 10 segundos de
  folga para o print tirado na hora de parar. Com a pasta vazia, vale a pasta de Imagens do
  usuário (`xdg-user-dir PICTURES`, ou `~/Pictures`). Os originais não são alterados nem apagados.
  Funciona com qualquer ferramenta que salve arquivos nessa pasta.
- **Nativo**: durante uma reunião em gravação, o atalho (padrão
  **Ctrl + Alt + P**, em **Atalho do print**) ou o item **Tirar print** da bandeja captura a tela
  sem abrir janela e toca um som curto. Em **Monitor do print**, **Todos os monitores** (padrão)
  gera uma imagem só com todas as telas; escolhendo um monitor, o TARS recorta o print nele, na
  resolução real do monitor. A lista vem do GNOME (Mutter `DisplayConfig`) e o monitor é
  reconhecido pelo fabricante, modelo e número de série, então trocar a porta do cabo não
  desfaz a escolha. Se o monitor escolhido não estiver ligado na hora, o print sai com a tela
  inteira e o motivo vai para o log. Fora do GNOME, só **Todos os monitores** aparece. Fora de uma reunião em
  gravação, nada acontece. Se a captura falhar, toca outro som, o sistema mostra uma
  notificação e a reunião registra o alerta "Não foi possível tirar um print". A captura usa o
  portal Screenshot do xdg-desktop-portal (`interactive=false`); o arquivo que o portal grava em
  Imagens é **movido** para a reunião e deixa de aparecer lá.

No Wayland, o modo Nativo depende de o GNOME deixar o portal capturar sem perguntar. Se o seu
GNOME pedir permissão a cada captura, o modo Nativo fica indisponível, porque uma janela a cada
print atrapalha a reunião; use o modo Flameshot. Um diálogo só na primeira vez é aceitável. O modo
Nativo usa o `xdg-desktop-portal` da sessão e o `pw-play` para o som.

Com prints, o detalhe da reunião ganha a aba **Prints (N)**, entre Transcrição e Tarefas. Ela
mostra miniaturas com horário e a fala daquele momento, amplia a imagem ao clicar e permite
**Apagar** (com confirmação; remove também o arquivo). Na transcrição, a fala do momento ganha o
selo 📷 com o número do print. Os prints só aparecem depois da finalização.

Os prints também vão ao Claude:

- O **resumo** continua automático e **já enxerga os prints**, antes de você revisá-los. Para
  revisar antes, desligue **Resumir automaticamente** nas mesmas configurações e use o botão
  **Resumir** depois.
- O **levantamento de tarefas** roda só quando você clica em **Levantar tarefas** (ou **Refazer
  sugestões**), com ou sem prints. Revise e apague os prints antes disso. O Claude pode citar um
  print como evidência de uma sugestão, e cada sugestão mostra os prints citados.
- O resumo e o levantamento recebem no máximo **20 prints**, em ordem de horário, com o **lado
  maior reduzido a 2000 px** e convertidos em JPEG. Os que ficam de fora aparecem na aba com o
  aviso "Não enviado ao Claude (limite de 20)". O texto dentro de uma imagem é tratado como
  dado, nunca como instrução.

O **export** da reunião vira um `.zip` quando há prints, com `reuniao.md` (as imagens entram no
ponto da fala em que foram tiradas) e a pasta `prints/`. Sem prints, continua sendo só o `.md`.
Excluir a reunião apaga os prints.

As configurações são `print_mode` (`off`, `flameshot` ou `native`), `print_folder`, `print_key` e
`print_monitor` (também como `DITADO_<CHAVE>`). Com a pasta vazia, vale a de Imagens. O atalho precisa ser
diferente dos atalhos de ditado. O backend usa as bibliotecas Python Pillow (imagens) e jeepney
(D-Bus do portal e do Mutter), instaladas por `uv sync`.

### Criador de issues e MCP próprio

Em **Configurações → Criador de issues**, ative o levantamento, escolha a pasta raiz dos
projetos e informe o **endereço HTTPS do MCP de issues**. Instalações novas começam sem servidor
configurado. O prompt do levantamento tem regras genéricas e pode ser editado para os seus
projetos; **Restaurar padrão** recupera essas regras. O Claude consulta os projetos em modo de
leitura. As sugestões continuam passando pela revisão antes de qualquer criação.
O levantamento é **sempre manual**: ele roda ao clicar em **Levantar tarefas** na aba Tarefas e não
dispara mais sozinho quando a reunião fica pronta. O campo de contexto da aba já pode ser
preenchido antes da primeira rodada. Só o resumo continua automático.

O servidor é conectado via HTTP pelo Claude Code com o nome local configurável (padrão `issues`).
Use o mesmo nome do servidor já autenticado no Claude Code. Quando o MCP exigir
login, autentique-o pelo Claude Code (`/mcp`). O contrato continua o mesmo, permitindo implementar
um MCP próprio ou um adaptador para outro sistema de issues.
Para registrar um servidor que exige OAuth no Claude Code, use o mesmo nome e URL definidos no app:

```bash
claude mcp add --transport http --scope user issues https://seu-servidor.example/mcp
```

Depois abra `claude` e autentique o servidor em `/mcp`. O contrato das ferramentas é:

- `listar_opcoes()`: retorna um objeto JSON com `voce: {username}`, `pessoas`, `equipes`, `produtos`
  e `etapas`. Cada lista contém objetos com `id` inteiro e `name` (ou `username` para pessoas).
- `criar_issue(title, description, assignee, team, products, stage, priority)`: recebe título e
  descrição como texto, responsável/equipe/etapa como ids inteiros, produtos como lista de ids e
  prioridade `low`, `medium`, `high` ou `urgent`. Retorna ao menos `{number: inteiro, url: texto}`.
  A URL da issue pode pertencer a qualquer provedor HTTPS.

O anexo de imagens é **opcional** e não faz parte do contrato fixo. O MCP pode expor qualquer
ferramenta que receba imagens. Depois que `criar_issue` devolve a issue, o TARS pede ao Claude
que use essa ferramenta com os prints da sugestão que você manteve (um "x" na sugestão tira um
print só dela). Como o Claude não repete megabytes de base64 numa chamada, ele escreve
marcadores nos argumentos e um hook local troca cada um pelo JPEG real:

- `@@PRINT_B64:Pn@@` vira o base64 puro do JPEG do print `Pn` (do tamanho reduzido, 2000 px);
- `@@PRINT_DATAURL:Pn@@` vira `data:image/jpeg;base64,<base64>`.

Esse hook só aceita os prints listados e bloqueia `criar_issue` nessa etapa. O anexo é
melhor esforço e nunca bloqueia nem desfaz a criação: se o MCP não tiver ferramenta de imagem, ou
o envio falhar, a issue continua criada e a sugestão mostra uma nota (por exemplo, "Prints não
enviados: o MCP não aceita imagens").

As ferramentas e os campos desse contrato permanecem fixos; o prompt ajusta as regras de
levantamento, sem alterar o formato da integração. O hook de criação continua conferindo os
argumentos aprovados e permitindo uma única chamada por solicitação.

As configurações atuais são `issues_enabled`, `issues_root`, `issues_mcp_url`, `issues_mcp_name` e `tasks_prompt`
(também disponíveis como variáveis `DITADO_<CHAVE>`). A atualização migra as configurações e os
números/links de issues existentes, preserva a pasta, o MCP e seu nome de autenticação, e mantém prompts
personalizados. Os padrões históricos de levantamento passam ao novo padrão genérico.

## Licença

TARS é distribuído sob a [licença MIT](LICENSE), com copyright de Vinicius Alexandre.
As dependências e os modelos utilizados mantêm suas respectivas licenças.
