# Lucy — Assistente Virtual Pessoal (estilo Jarvis)

Assistente em Python que **escuta**, **fala**, **vê** e **executa tarefas no PC**. Roda **100% gratuita e offline** com Ollama.

## Stack 100% gratuita

| Componente | Tecnologia | Custo |
|------------|-----------|-------|
| Cérebro LLM | Ollama (Llama 3.1, Qwen, Mistral) | 🆓 local |
| Visão multimodal | llama3.2-vision (Ollama) | 🆓 local |
| Speech-to-text | faster-whisper | 🆓 local |
| Text-to-speech | edge-tts (Microsoft) | 🆓 |
| Wake word | openwakeword | 🆓 local |
| Memória vetorial | ChromaDB | 🆓 local |
| Browser automation | Playwright | 🆓 |
| Email/Telegram/WhatsApp/Drive/Sheets | APIs gratuitas | 🆓 |

## Capacidades

- Conversa por voz ou texto em PT-BR
- Lembra e aprende a cada conversa (RAG vetorial)
- Abre/fecha apps, controla mouse/teclado, screenshots
- Lê/escreve arquivos, manipula planilhas Excel
- Envia email (Gmail), Telegram, WhatsApp
- Google Drive e Sheets
- Navegador automatizado (preenche formulários em sites)
- Vê pela webcam e na tela (descreve com IA)

## Instalação

### Pré-requisitos
- Python 3.10+
- Microfone/alto-falantes
- Webcam (opcional)

### Modo grátis com Ollama (recomendado)

```bash
# 1. Instale Ollama: https://ollama.com (1 clique)
# 2. Baixe modelos
ollama pull llama3.1:8b
ollama pull llama3.2-vision    # opcional, para visão
```

### Setup do projeto

```bash
git clone https://github.com/<seu-usuario>/lucy.git
cd lucy

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
playwright install chromium     # opcional (browser automation)

cp .env.example .env            # ajuste se necessário (default: Ollama)

python main.py                  # voz com wake word
python main.py --text           # modo texto
python main.py --no-wake        # voz por Enter
```

### Modo grátis em nuvem (Groq)

Se seu PC for fraco para LLM local:
1. Pegue chave grátis: https://console.groq.com
2. No `.env`:
```
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_sua_chave
```

## Exemplos

> "Lucy, que horas são?"
> "Lucy, abre o Chrome"
> "Lucy, lembre que minha reunião é às 14h"
> "Lucy, qual minha próxima reunião?"
> "Lucy, o que você está vendo?" (webcam)
> "Lucy, leia o que está na minha tela"
> "Lucy, manda email pro João dizendo que cheguei"
> "Lucy, manda WhatsApp pro 11999999999"
> "Lucy, cria planilha de despesas em ~/Documents"
> "Lucy, faz upload do relatório.pdf pro Drive"

## Estrutura

```
lucy/
├── main.py
├── config.py
├── requirements.txt
├── .env.example
└── lucy/
    ├── core/      # brain, memory, logger
    ├── voice/     # stt, tts, wake_word
    ├── vision/    # camera, analyzer
    └── tools/     # system, memory, pc, file, spreadsheet,
                   # email, telegram, whatsapp, browser,
                   # google, vision
```

## Segurança

Ações sensíveis (apagar, enviar email/WhatsApp, executar shell, etc.) **pedem confirmação automaticamente**. Configure `CONFIRM_DANGEROUS_ACTIONS=false` no `.env` para desabilitar (não recomendado).
