# Mapa de Apoio

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20externas-10b981)
![Tests](https://img.shields.io/badge/Unittest-9%2F9%20passing-10b981)
![Data](https://img.shields.io/badge/Data-100%25%20sintético-6366f1)

Protótipo que transforma um diretório de serviços comunitários em uma busca por município, categoria e texto livre. Demonstra uma fatia completa de produto: limpeza de dados, API, interface e testes. **O catálogo é 100% sintético; não use para encontrar atendimento real.**

## Interface em execução

![Tela do Mapa de Apoio exibindo filtros e catálogo fictício](docs/images/demo.png)

## Rode em um minuto

Requer Python 3.10+; sem pacotes externos, credenciais ou chamadas de rede externa.

```bash
python app.py
```

Abra **http://127.0.0.1:8000**. Se o comando no seu computador for `python3` ou `py`, use-o no lugar de `python`. A demonstração só escuta no próprio computador. Para parar, use `Ctrl+C`.

Teste na interface: filtre **Santo André** + **Alimentação**. Deve aparecer **Estação Aurora** uma vez. Em seguida, procure algo inexistente para ver o resultado vazio.

## Do CSV à busca

```text
catalogo.csv (8 linhas) → validação de esquema & normalização → deduplicação heurística
      ├── 5 registros válidos → GET /api/servicos (busca sem acentos/caixa)
      └── 3 descartados       → GET /api/qualidade (contagem + linha + motivo)
```

1. **Entrada:** `catalogo.csv` tem oito registros inventados de duas origens simuladas. Não contém nomes de pessoas, endereços ou contatos.
2. **Tratamento:** valida o esquema, limpa espaços, usa rótulos definidos para categorias e modalidades, e põe registros inválidos e duplicados no relatório. Em conflito, o primeiro registro válido do arquivo vence. O critério de duplicata compara nome, município, categoria e modalidade ignorando acentos e caixa. Isso é uma heurística, não resolução real de entidades.
3. **Saída:** cinco registros válidos; três descartados (duplicata de unidade, conflito de ID e campo vazio). A busca combina filtros, ignora maiúsculas e acentos e retorna a origem sintética de cada registro. Não registra o conteúdo digitado nos logs.

| Rota de leitura | Resultado |
| --- | --- |
| `GET /` | Interface local |
| `GET /api/servicos?municipio=santo%20andre&categoria=alimentacao` | Lista filtrada e aviso de demonstração |
| `GET /api/qualidade` | Contagem de aprovados e descartados, com linha e motivo |

Filtros inválidos ou repetidos retornam `400`; rota desconhecida retorna `404`. Consulte `app.py` e `test_app.py` para o contrato mínimo.

## Testes e limites

```bash
python -m unittest -v
```

Os **9 testes** automatizados cobrem tratamento do CSV e requisições reais à API em localhost. O servidor da biblioteca padrão é apenas para demonstração, não para produção. A interface é um catálogo, não um mapa geográfico. Não há serviço real, SLAs, login, deploy nem validação com usuários.

**Próximo passo concreto:** selecionar uma única base municipal com licença e política de atualização explícitas. Implementar o adaptador separado, registrar fonte/data e colocar o catálogo sintético ao lado da fonte real, sem misturar os dois. Validar com alguém do atendimento social antes de publicar dados de utilidade pública.
