#!/usr/bin/env python3
"""Alterna turnos entre gpt e agy usando propostas/debate.md e propostas/.turno."""
import argparse
import fcntl
import os
from pathlib import Path
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
SHARED = BASE / 'propostas'
VALID_AGENTS = ('gpt', 'agy')
REQUIRED_SECTIONS = (
    'ANÁLISE DA PROPOSTA ANTERIOR',
    'MINHA PROPOSTA ATUAL',
    'CONDIÇÃO PARA CONSENSO',
)
HEADER_RE = re.compile(
    r'^\[AGENTE\]:\s*(?P<agent>[^\n]+)\n'
    r'\[TURNO\]:\s*(?P<turn>\d+)\s*\n'
    r'\[STATUS\]:\s*(?P<status>EM_DEBATE|CONSENSO_ATINGIDO)\s*$',
    re.M,
)
MARKER_RE = re.compile(r'<!--\s*proximo-turno:\s*(gpt|agy|CONSENSO_ATINGIDO)\s*-->')


def normalize_agent(raw):
    tokens = raw.strip().lower().split()
    if not tokens or tokens[0] not in VALID_AGENTS:
        raise ValueError(f'Identidade de agente inválida: {raw!r}')
    return tokens[0]


def parse_turns(transcript):
    turns = []
    for match in HEADER_RE.finditer(transcript):
        turns.append({
            'agent': normalize_agent(match.group('agent')),
            'turn': int(match.group('turn')),
            'status': match.group('status'),
        })
    return turns


def next_expected_turn(transcript, turns):
    if turns:
        return turns[-1]['turn'] + 1
    return 2 if transcript.strip() else 1


def parse_reply(reply, expected_agent, expected_turn):
    cleaned = reply.strip()
    headers = list(HEADER_RE.finditer(cleaned))
    if not headers or headers[0].start() != 0:
        raise ValueError(
            f'{expected_agent}: resposta deve iniciar com [AGENTE], [TURNO] numérico e [STATUS] válidos'
        )
    if len(headers) > 1:
        raise ValueError(
            f'{expected_agent}: resposta contém {len(headers)} registros de turno; apenas 1 é permitido'
        )
    if MARKER_RE.search(cleaned):
        raise ValueError(
            f'{expected_agent}: resposta não pode conter marcador <!-- proximo-turno: ... -->'
        )
    match = headers[0]
    declared_agent = normalize_agent(match.group('agent'))
    if declared_agent != expected_agent:
        raise ValueError(
            f'{expected_agent}: identidade divergente em [AGENTE]: {match.group("agent")!r}'
        )
    declared_turn = int(match.group('turn'))
    if declared_turn != expected_turn:
        raise ValueError(
            f'{expected_agent}: turno esperado {expected_turn}, recebido {declared_turn}'
        )
    for section in REQUIRED_SECTIONS:
        if f'### {section}' not in cleaned:
            raise ValueError(f'{expected_agent}: seção ausente: {section}')
    return {
        'agent': declared_agent,
        'turn': declared_turn,
        'status': match.group('status'),
    }


def run(limit, timeout):
    # Abre antes de acionar as CLIs: falha cedo se a pasta não for gravável.
    with (SHARED / '.coordenador.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for _ in range(limit):
            debate_path = SHARED / 'debate.md'
            turno_path = SHARED / '.turno'
            transcript = debate_path.read_text() if debate_path.exists() else ''
            committed = MARKER_RE.findall(transcript)
            if committed:
                agent = committed[-1]
            elif turno_path.exists():
                agent = turno_path.read_text().strip()
            else:
                raise ValueError('Nenhum marcador em debate.md nem arquivo propostas/.turno encontrado')
            if agent == 'CONSENSO_ATINGIDO':
                print('Consenso já registrado.', flush=True)
                return
            if agent not in VALID_AGENTS:
                raise ValueError(f'Turno desconhecido: {agent!r}')
            other = 'agy' if agent == 'gpt' else 'gpt'
            turns = parse_turns(transcript)
            expected_turn = next_expected_turn(transcript, turns)
            prompt = (
                f'Você é {agent}, debatendo com {other}. Faça exatamente uma rodada. '
                'Não altere arquivos nem acione outras IAs: o coordenador salva sua resposta. '
                'Responda diretamente à rodada mais recente do oponente. Não invente fontes '
                'ou aceite consenso sem concordância explícita. Se aceitar integralmente a '
                'decisão final anterior, use CONSENSO_ATINGIDO e confirme sem mudar os termos. '
                f'Inicie a resposta exatamente com:\n[AGENTE]: {agent}\n[TURNO]: {expected_turn}\n'
                '[STATUS]: EM_DEBATE ou CONSENSO_ATINGIDO\n'
                'Inclua as seções ### ANÁLISE DA PROPOSTA ANTERIOR, ### MINHA PROPOSTA ATUAL '
                '(até dois parágrafos), ### CONDIÇÃO PARA CONSENSO.\n\n'
                'Sua defesa:\n' + (BASE / agent / 'defesa.md').read_text()
                + '\n\nDocumentos do debate:\n' + transcript
            )
            command = (
                ['codex', 'exec', '--sandbox', 'read-only', '--ephemeral',
                 '--skip-git-repo-check', '-']
                if agent == 'gpt'
                else ['gemini', '--approval-mode', 'plan', '--output-format', 'text',
                      '-p', 'Responda à solicitação fornecida na entrada padrão.']
            )
            print(f'Acionando {agent} (turno {expected_turn})...', flush=True)
            result = subprocess.run(
                command, input=prompt, text=True,
                capture_output=True, cwd=BASE / agent,
                timeout=timeout, check=False,
            )
            (SHARED / f'{agent}-execucao.log').write_text(result.stderr)
            if result.returncode:
                raise RuntimeError(
                    f'{agent} saiu com código {result.returncode}; veja {agent}-execucao.log'
                )
            reply = result.stdout.strip()
            current = parse_reply(reply, agent, expected_turn)
            last_turn = turns[-1] if turns else None
            agreed = (
                current['status'] == 'CONSENSO_ATINGIDO'
                and last_turn is not None
                and last_turn['status'] == 'CONSENSO_ATINGIDO'
                and last_turn['agent'] == other
            )
            # Substituição atômica inclui a próxima vez no próprio registro para recuperação.
            destination = 'CONSENSO_ATINGIDO' if agreed else other
            prefix = (transcript.rstrip() + '\n\n') if transcript.strip() else ''
            record = prefix + reply + f'\n\n<!-- proximo-turno: {destination} -->\n'
            temp = SHARED / '.debate.tmp'
            temp.write_text(record)
            os.replace(temp, debate_path)
            turno_path.write_text(destination + '\n')
            print(f'{agent} terminou (turno {expected_turn}). Próximo: {destination}', flush=True)
            if agreed:
                return
        print('Limite de rodadas alcançado; execute novamente para continuar.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rodadas', type=int, default=6)
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    try:
        if args.rodadas < 1 or args.timeout < 1:
            raise ValueError('rodadas e timeout devem ser positivos')
        run(args.rodadas, args.timeout)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f'Coordenador interrompido: {error}', file=sys.stderr)
        sys.exit(1)
