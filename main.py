"""
Lucy - Assistente Virtual Pessoal
Entry point.

Modos:
  python main.py             # voz (wake word + microfone)
  python main.py --text      # texto
  python main.py --no-wake   # voz sem wake word (ativa por Enter)
"""
from __future__ import annotations

import argparse
import asyncio
import sys

import config
from lucy.core.logger import banner, console, get_logger, heard, say

# Registra todas as tools via @tool decorator
from lucy.tools import (  # noqa: F401
    system_tools, memory_tools, pc_tools, file_tools, spreadsheet_tools,
    email_tools, telegram_tools, whatsapp_tools, browser_tools, google_tools,
    vision_tools,
)

log = get_logger(__name__)
EXIT_COMMANDS = {"sair", "tchau", "encerrar", "desligar", "exit", "quit"}


def _check_config() -> bool:
    problems = config.validate()
    if problems:
        console.print("[bold red]Configuração incompleta:[/bold red]")
        for p in problems:
            console.print(f"  - {p}")
        console.print("\nEdite o arquivo [cyan].env[/cyan] e rode novamente.")
        return False
    return True


def _is_exit(text: str) -> bool:
    if not text:
        return False
    t = text.strip().lower().rstrip(".!?")
    return t in EXIT_COMMANDS or any(t.endswith(" " + c) for c in EXIT_COMMANDS)


def run_text_mode() -> None:
    from lucy.core.brain import get_brain
    banner("Lucy — modo TEXTO")
    console.print("Digite suas mensagens. Sair: " + ", ".join(sorted(EXIT_COMMANDS)))
    brain = get_brain()
    say(f"Olá, {config.USER_NAME}. Como posso ajudar?")
    while True:
        try:
            user_input = console.input("\n[bold yellow]Você:[/bold yellow] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            break
        if not user_input:
            continue
        if _is_exit(user_input):
            say("Até mais!")
            break
        response = brain.think(user_input)
        if response:
            say(response)


async def run_voice_mode(use_wake_word: bool = True) -> None:
    from lucy.core.brain import get_brain
    from lucy.voice.stt import get_stt
    from lucy.voice.tts import get_tts

    banner("Lucy — modo VOZ")
    brain = get_brain()
    tts = get_tts()
    stt = get_stt()

    wake = None
    if use_wake_word and config.WAKE_WORD_ENABLED:
        from lucy.voice.wake_word import get_wake_word
        wake = get_wake_word()
        console.print(f"Wake word: [cyan]{config.WAKE_WORD}[/cyan]. Ctrl+C para sair.")
    else:
        console.print("Modo sempre-escutando. Ctrl+C para sair.")

    saudacao = f"Olá, {config.USER_NAME}. Estou pronta."
    say(saudacao)
    await tts.speak(saudacao)

    try:
        while True:
            if wake is not None:
                wake.wait_for_wake_word()
                await tts.speak("Sim?")
            else:
                console.print("[dim]Pressione Enter e fale...[/dim]")
                await asyncio.get_event_loop().run_in_executor(None, input)

            console.print("[dim]Escutando...[/dim]")
            user_input = await asyncio.get_event_loop().run_in_executor(None, stt.listen)
            if not user_input:
                await tts.speak("Não entendi. Pode repetir?")
                continue
            heard(user_input)
            if _is_exit(user_input):
                await tts.speak("Até mais!")
                break
            response = await asyncio.get_event_loop().run_in_executor(
                None, brain.think, user_input)
            if response:
                say(response)
                await tts.speak(response)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompido.[/yellow]")


def main() -> int:
    parser = argparse.ArgumentParser(description="Lucy - Assistente Virtual Pessoal")
    parser.add_argument("--text", action="store_true", help="Modo texto.")
    parser.add_argument("--no-wake", action="store_true", help="Voz sem wake word.")
    args = parser.parse_args()

    if not _check_config():
        return 1
    try:
        if args.text:
            run_text_mode()
        else:
            asyncio.run(run_voice_mode(use_wake_word=not args.no_wake))
    except KeyboardInterrupt:
        console.print("\n[yellow]Encerrado.[/yellow]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
