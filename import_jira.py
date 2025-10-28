#!/usr/bin/env python3
"""
Import Jira CSV into personal-os format
Generates BACKLOG.md + structured tasks for P0/P1 items
"""

import csv
import re
from datetime import datetime
from pathlib import Path

def clean_text(text):
    """Remove encoding artifacts from text"""
    if not text:
        return ""
    # Fix common encoding issues
    replacements = {
        '√ß': 'ç',
        '√£': 'ã',
        '√©': 'é',
        '√≠': 'í',
        '√≥': 'ó',
        '√ļ': 'ú',
        '√™': 'ê',
        '√Æ': 'Ã',
        '√ì': 'Ì',
        '‚Äö√Ñ√∂': 'ó',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.strip()

def calculate_priority(impact, effort, roadmap, ai_powered):
    """
    Calculate priority based on impact, effort, roadmap timing, and AI features
    P0 = Critical (High impact + Agora/Now)
    P1 = Important (High impact + near-term OR AI-powered features)
    P2 = Normal (Medium priority)
    P3 = Low (Low impact or no roadmap)
    """
    try:
        impact_val = int(impact) if impact else 0
        effort_val = int(effort) if effort else 0
        is_ai = str(ai_powered) == "1"
    except:
        impact_val = 0
        effort_val = 0
        is_ai = False

    roadmap = clean_text(roadmap).lower()

    # P0: High impact (4-5) + "Agora" (Now)
    if impact_val >= 4 and "agora" in roadmap:
        return "P0"

    # P1: High impact + short term OR AI-powered features
    if (impact_val >= 4 and ("curto" in roadmap or "agora" in roadmap)) or is_ai:
        return "P1"

    # P2: Medium impact or defined roadmap
    if impact_val >= 2 or roadmap:
        return "P2"

    # P3: Low priority or undefined
    return "P3"

def map_status(progress):
    """Map Jira progress to personal-os status"""
    progress = clean_text(progress).lower()

    if "concluídos" in progress or "conclu" in progress:
        # Check if partially complete
        if "em andamento" in progress or "pendentes" in progress:
            return "s"  # started (has work in progress)
        return "d"  # done

    if "em andamento" in progress:
        return "s"  # started

    return "n"  # not_started

def map_category(jornadas):
    """Map Jira 'Jornadas' to personal-os categories"""
    jornadas = clean_text(jornadas).lower()

    if "receber" in jornadas:
        return "technical"  # Receiving payments is technical
    elif "pagar" in jornadas:
        return "technical"  # Paying is technical
    elif "insight" in jornadas:
        return "research"  # Analytics/insights
    elif "transversais" in jornadas or "conciliacao" in jornadas:
        return "technical"  # Cross-cutting or reconciliation
    else:
        return "other"

def sanitize_filename(title):
    """Create safe filename from title"""
    # Remove special chars, keep alphanumeric and spaces
    safe = re.sub(r'[^\w\s-]', '', title.lower())
    # Replace spaces with hyphens
    safe = re.sub(r'[-\s]+', '-', safe)
    return safe[:50]  # Limit length

def create_task_file(item, tasks_dir):
    """Create individual task file in Tasks/ directory"""
    title = clean_text(item['Resumo'])
    priority = item['priority']
    status = item['status']
    category = item['category']

    # Extract relevant fields
    objetivo = clean_text(item['Objetivo'])
    impacto = item['Impacto']
    esforco = item['Esforço']
    roadmap = clean_text(item['Roteiro - Desenvolvimento'])
    jornadas = clean_text(item['Jornadas'])
    ai_powered = "Sim" if item['AI-powered'] == "1" else "Não"
    squad = clean_text(item['Squad'])
    workshop = clean_text(item['Workshop AI'])

    # Create filename
    filename = f"{sanitize_filename(title)}.md"
    filepath = tasks_dir / filename

    # Build task content
    content = f"""---
title: {title}
category: {category}
priority: {priority}
status: {status}
created_date: {datetime.now().strftime('%Y-%m-%d')}
source: Jira Import
jira_fields:
  impacto: {impacto}
  esforco: {esforco}
  roadmap: {roadmap}
  squad: {squad}
  ai_powered: {ai_powered}
---

# {title}

## Context

**Origem:** Importado do Jira (Roadmap de Produto)

**Objetivo:** {objetivo}

**Jornada:** {jornadas}

**AI-Powered:** {ai_powered}
{f"**Workshop AI:** {workshop}" if workshop else ""}

**Squad Responsável:** {squad if squad else "Não definido"}

### Alinhamento com Goals
{get_goal_alignment(objetivo, roadmap, ai_powered)}

### Métricas de Priorização
- **Impacto:** {impacto}/5
- **Esforço:** {esforco}/5
- **Roadmap:** {roadmap}

## Next Actions

- [ ] Revisar escopo e requisitos detalhados
- [ ] Validar prioridade com stakeholders
- [ ] Definir critérios de sucesso mensuráveis
- [ ] Quebrar em tasks técnicas menores
- [ ] Alinhar com squad {squad if squad else "apropriado"}

## Progress Log

- {datetime.now().strftime('%Y-%m-%d')}: Importado do Jira. Aguardando refinamento.
"""

    # Write file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    return filename

def get_goal_alignment(objetivo, roadmap, ai_powered):
    """Map initiative to goals from GOALS.md"""
    objetivo_lower = objetivo.lower()
    roadmap_lower = roadmap.lower()

    alignments = []

    # Map to goals based on objectives
    if "receita" in objetivo_lower:
        alignments.append("- **Foco em Deals (12-mês):** Iniciativas de receita aumentam potencial de fechamento")

    if "retenção" in objetivo_lower:
        alignments.append("- **Retenção de Clientes:** Reduz churn e aumenta lifetime value")

    if "atrair" in objetivo_lower or "expandir" in objetivo_lower:
        alignments.append("- **Crescimento:** Expande base de usuários e market share")

    if ai_powered == "Sim":
        alignments.append("- **Diferenciação Tecnológica:** Features de IA aumentam competitividade")

    if "agora" in roadmap_lower:
        alignments.append("- **Prioridade P0:** Alinhado com execução imediata do roadmap")

    if not alignments:
        alignments.append("- **Nota:** Revisar alinhamento com objetivos estratégicos em GOALS.md")

    return "\n".join(alignments)

def main():
    # Read CSV data (hardcoded from user input)
    csv_data = """Resumo,Objetivo,Insights,Impacto,Esforço,Roteiro - Desenvolvimento,Progresso da entrega,AI-powered,Jornadas,PPM,Eficiencia/Controle,Criado,Roteiro - Discovery,Pontuação de impacto,Workshop AI,Squad
Nova entidade de cobrança,Aumentar a retenção, Atrair os usuários, Expandir horizontes,1,3,3,Agora,Itens concluídos: 1 de 48 tickets | Em andamento: 23 de 48 tickets | Itens Pendentes: 24 de 48 tickets,0,Receber,Processo, Monitoramento,Eficiencia, Controle e Visibilidade,set 25, 2025 03:24 PM,Feito,60,,Plataforma
Nova régua de cobrança,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,3,2,Agora,,0,Receber,Processo, Monitoramento,Eficiencia, Controle e Visibilidade,set 30, 2025 10:20 AM,Feito,60,,Plataforma
Nova experiência de recebimentos,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,1,3,2,Agora,,0,Receber,Processo, Planejamento, Monitoramento,Eficiencia, Controle e Visibilidade,set 30, 2025 10:20 AM,Agora,60,,Plataforma
Pix Automatico para recorrencia,Aumentar a receita, Atrair os usuários, Expandir horizontes,0,4,2,Curto Prazo,,0,Receber,Processo,Eficiencia, Controle e Visibilidade,out 09, 2025 02:47 PM,Curto Prazo,80,,Plataforma
Adequação da plataforma para a Reforma Tributária,Aumentar a retenção,0,5,1,Curto Prazo,,0,Receber,Processo,Eficiencia,set 25, 2025 04:09 PM,Agora,100,,Plataforma
Agendamento de pagamentos,Aumentar a receita, Aumentar a retenção, Atrair os usuários,0,3,2,Curto Prazo,,0,Pagar,Processo,Eficiencia, Controle e Visibilidade,set 25, 2025 04:18 PM,Médio Prazo,60,,Plataforma
Etiquetas (tags) para pagamentos e recebimentos,Aumentar a retenção, Expandir horizontes,0,4,3,Curto Prazo,,0,Insights,Monitoramento,Controle e Visibilidade,set 30, 2025 09:58 AM,Curto Prazo,80,,Plataforma
Revamp de planilhas de importação,Aumentar a retenção,0,5,2,Curto Prazo,,0,Transversais,Processo,Eficiencia,set 30, 2025 10:09 AM,Agora,100,,Plataforma
Revisitar Lista de Pagamentos + edição em massa,Aumentar a retenção,0,5,2,Curto Prazo,,1,Pagar,Processo,Eficiencia,set 30, 2025 10:10 AM,Agora,100,,Plataforma
Revisitar central e detalhe de pagamentos,Aumentar a retenção, Atrair os usuários,0,5,2,Curto Prazo,,0,Pagar,Processo,,out 23, 2025 02:57 PM,Curto Prazo,100,,Plataforma
Nova experiência de recorrência,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,1,4,4,Curto Prazo,,0,Receber,Processo, Planejamento, Monitoramento,Eficiencia, Controle e Visibilidade,set 30, 2025 10:21 AM,Agora,80,,Plataforma
Melhorias nos relatórios avançados,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,3,2,Curto Prazo,,0,Insights,Monitoramento,Controle e Visibilidade, Outro,out 15, 2025 04:48 PM,Curto Prazo,60,,Plataforma
Viabilizar envios de cobrança via WhatsApp,Aumentar a receita, Atrair os usuários, Expandir horizontes,0,3,3,Curto Prazo,,0,Receber,Processo,Eficiencia,out 06, 2025 04:18 PM,Médio Prazo,60,,Plataforma
Beyond Banking Mobile Experience,Aumentar a receita, Atrair os usuários, Expandir horizontes,0,3,4,Curto Prazo,,1,Transversais,Processo, Monitoramento,Eficiencia, Controle e Visibilidade,out 06, 2025 04:48 PM,Curto Prazo,60,,Plataforma
Evoluir nível de automação no preenchimento e classificação de lançamentos,Aumentar a retenção, Atrair os usuários,1,4,3,Curto Prazo,,1,Transversais,Processo,Eficiencia,out 06, 2025 04:56 PM,Curto Prazo,80,,
Criar vínculo entre parcelas de entradas e saídas,Aumentar a retenção,0,3,3,Médio Prazo,,0,Transversais,Processo, Monitoramento,Controle e Visibilidade,out 06, 2025 04:09 PM,Médio Prazo,60,,
Facilitar o lançamento de rateio em pagamentos e recebimentos,Aumentar a retenção, Atrair os usuários,1,2,2,Médio Prazo,Itens concluídos: 1 de 2 tickets | Em andamento: 1 de 2 tickets | Itens Pendentes: 0 de 2 tickets,0,Transversais,Processo,Eficiencia,out 06, 2025 04:23 PM,Médio Prazo,40,,
Nova experiência de NFS-e,Aumentar a retenção,1,3,3,Médio Prazo,,1,Receber,Processo,Eficiencia,out 06, 2025 04:44 PM,Médio Prazo,60,,
Conciliação n:m,,0,0,0,Médio Prazo,,0,,,,,out 24, 2025 06:51 PM,Médio Prazo,0,,
Refinar estrutura para gestão e permissionamento MultiCNPJ,Atrair os usuários, Expandir horizontes,0,3,5,Longo prazo,,0,Transversais,Processo, Monitoramento,Controle e Visibilidade,out 06, 2025 04:07 PM,Longo prazo,60,,
Amortização de despesas (aka rateio de competência),Aumentar a retenção,1,1,2,Longo prazo,,0,Transversais,Processo, Monitoramento,Controle e Visibilidade,out 06, 2025 04:38 PM,Longo prazo,20,,Plataforma
Integração com Hubspot para recebimentos,Atrair os usuários, Expandir horizontes,0,2,2,,,0,Receber,Processo,Eficiencia,out 16, 2025 02:01 PM,Agora,40,,Plataforma
Nova experiência para pagamento de folha de pagamentos,Atrair os usuários, Expandir horizontes,0,0,0,,,0,Pagar,Processo,Eficiencia,set 30, 2025 10:11 AM,Médio Prazo,0,,Plataforma
Geração de planilha para Dominio,Aumentar a retenção,1,3,2,,,1,Transversais,Processo, Outro,Outro,set 30, 2025 10:19 AM,Curto Prazo,60,,Plataforma
Revisitar ações em massa em Recebimentos,Aumentar a retenção,0,2,2,,,1,Receber,Processo,Eficiencia,out 02, 2025 10:21 AM,Curto Prazo,40,,Plataforma
Perfis de usuários,Expandir horizontes,0,3,2,,,0,Transversais,Outro,Controle e Visibilidade,out 02, 2025 07:06 PM,Curto Prazo,60,,Plataforma
Revisão da experiência de extrato e conciliação,Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,4,2,,,0,Conciliacao/Conta,Processo, Monitoramento,,out 23, 2025 02:18 PM,Agora,80,,Plataforma
Sugestão de classificações de pagamentos e recebimentos por IA,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,5,3,,,1,Transversais,Processo, Planejamento, Monitoramento,,out 23, 2025 02:22 PM,Agora,100,Case Conciliação, Case Captura,Plataforma
Match de lançamentos capturados sugerido por IA,Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,4,4,,,1,Pagar,Processo, Monitoramento,,out 23, 2025 02:24 PM,Curto Prazo,80,Case Captura,Plataforma
Nova experiência de captura de pagamentos,Aumentar a retenção, Atrair os usuários,0,3,3,,,0,Pagar,Processo,,out 23, 2025 02:25 PM,Curto Prazo,60,Case Captura,Plataforma
Expandir a cobertura de busca de NFS-e na captura de pagamentos,Aumentar a retenção, Atrair os usuários,0,3,3,,,0,Pagar,Processo,Eficiencia,out 23, 2025 02:26 PM,Curto Prazo,60,Case Captura,Plataforma
Sugestão de regras de extrato por IA,Aumentar a receita, Aumentar a retenção, Atrair os usuários, Expandir horizontes,0,5,4,,,1,Conciliacao/Conta,Processo,,out 23, 2025 02:33 PM,Curto Prazo,100,Case Conciliação,Plataforma
Setup de plano de contas, NFS-e e cadastro de pessoas com IA,Atrair os usuários, Expandir horizontes,0,4,5,,,1,Transversais,Processo,,out 23, 2025 02:36 PM,Médio Prazo,80,Case Setup,Plataforma
Refactor do processo de abertura de contas Kamino,Aumentar a receita, Expandir horizontes,0,2,3,,,0,Transversais,Outro,,out 23, 2025 02:38 PM,,40,,
Revisitar critérios para conciliação de extrato (contas nao Kamino),Aumentar a retenção,0,4,2,,,0,Conciliacao/Conta,Processo, Monitoramento,,out 23, 2025 02:49 PM,Curto Prazo,80,Case Conciliação,Plataforma
Melhorar conciliação Contas Kamino,Aumentar a retenção,0,3,2,,,0,Conciliacao/Conta,Processo, Monitoramento,Eficiencia, Controle e Visibilidade,out 24, 2025 06:50 PM,Curto Prazo,60,Case Conciliação,Plataforma
Recebimento via cartão de crédito white-label,Aumentar a receita, Atrair os usuários, Expandir horizontes,0,3,5,,,0,Receber,Processo,Outro,out 27, 2025 01:24 PM,Médio Prazo,60,,
Prestação de contas de gastos em cartão,,0,0,0,,,0,Pagar,Monitoramento,Controle e Visibilidade,out 27, 2025 01:26 PM,,0,,Serviços financeiros
Cartões na Apple e Google Wallet,,0,0,0,,,0,Pagar,Processo,Eficiencia,out 27, 2025 01:27 PM,,0,,Serviços financeiros"""

    # Parse CSV
    from io import StringIO
    reader = csv.DictReader(StringIO(csv_data))

    items = []
    for row in reader:
        # Calculate priority and status
        priority = calculate_priority(
            row['Impacto'],
            row['Esforço'],
            row['Roteiro - Desenvolvimento'],
            row['AI-powered']
        )
        status = map_status(row['Progresso da entrega'])
        category = map_category(row['Jornadas'])

        row['priority'] = priority
        row['status'] = status
        row['category'] = category
        items.append(row)

    # Sort by priority
    priority_order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
    items.sort(key=lambda x: priority_order[x['priority']])

    # Create Tasks directory if it doesn't exist
    tasks_dir = Path('Tasks')
    tasks_dir.mkdir(exist_ok=True)

    # Generate BACKLOG.md
    backlog_content = f"""# Backlog - Importado do Jira

*Última atualização: {datetime.now().strftime('%Y-%m-%d %H:%M')}*

Total de iniciativas: {len(items)}

## Resumo por Prioridade

"""

    # Count by priority
    priority_counts = {}
    for item in items:
        p = item['priority']
        priority_counts[p] = priority_counts.get(p, 0) + 1

    for p in ['P0', 'P1', 'P2', 'P3']:
        count = priority_counts.get(p, 0)
        backlog_content += f"- **{p}**: {count} iniciativas\n"

    backlog_content += "\n---\n\n"

    # Track created task files
    created_tasks = []

    # Add all items to backlog, create files for P0/P1
    for item in items:
        priority = item['priority']
        title = clean_text(item['Resumo'])
        objetivo = clean_text(item['Objetivo'])
        roadmap = clean_text(item['Roteiro - Desenvolvimento'])
        impacto = item['Impacto']
        esforco = item['Esforço']
        ai_powered = "🤖 AI" if item['AI-powered'] == "1" else ""
        squad = clean_text(item['Squad'])

        backlog_content += f"## [{priority}] {title} {ai_powered}\n\n"
        backlog_content += f"**Objetivo:** {objetivo}\n\n"
        backlog_content += f"**Roadmap:** {roadmap} | **Impacto:** {impacto}/5 | **Esforço:** {esforco}/5\n\n"
        if squad:
            backlog_content += f"**Squad:** {squad}\n\n"

        # Create task file for P0/P1
        if priority in ['P0', 'P1']:
            filename = create_task_file(item, tasks_dir)
            created_tasks.append((priority, title, filename))
            backlog_content += f"*→ Task criada: `Tasks/{filename}`*\n\n"

        backlog_content += "---\n\n"

    # Write BACKLOG.md
    with open('BACKLOG.md', 'w', encoding='utf-8') as f:
        f.write(backlog_content)

    # Print summary
    print(f"\n✅ Importação concluída!")
    print(f"\n📊 Estatísticas:")
    print(f"   - Total de iniciativas: {len(items)}")
    for p in ['P0', 'P1', 'P2', 'P3']:
        print(f"   - {p}: {priority_counts.get(p, 0)} iniciativas")

    print(f"\n📝 Arquivos criados:")
    print(f"   - BACKLOG.md (todas as {len(items)} iniciativas)")
    print(f"   - {len(created_tasks)} task files em Tasks/ (P0/P1)")

    print(f"\n🎯 Tasks estruturadas criadas:")
    for priority, title, filename in created_tasks:
        print(f"   [{priority}] {title[:60]}...")
        print(f"       → Tasks/{filename}")

    print(f"\n💡 Próximos passos:")
    print(f"   1. Revisar BACKLOG.md para ver todas as iniciativas")
    print(f"   2. Verificar tasks P0/P1 em Tasks/ e refinar conforme necessário")
    print(f"   3. Usar comando 'What should I work on today?' com seu AI assistant")

if __name__ == '__main__':
    main()
