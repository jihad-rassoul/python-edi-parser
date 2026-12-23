# Parser EDI posicional

Quem trabalha com integração já viu arquivo texto de largura fixa: sem vírgula, sem JSON, cada campo numa posição combinada. Este projeto é um parser desse tipo de arquivo, com um layout de exemplo que eu mesmo defini (fictício, não é layout de empresa nenhuma), convertendo o arquivo para JSON.

```bash
python3 edi_parser.py exemplos/pedido_exemplo.txt
python3 edi_parser.py exemplos/pedido_exemplo.txt --saida pedido.json
```

## Layout

Três tipos de registro. Posições contando a partir de 1.

**HDR — cabeçalho do pedido (51 caracteres)**

| Posição | Tamanho | Campo |
| --- | ---: | --- |
| 1-3 | 3 | literal `HDR` |
| 4-13 | 10 | número do pedido, alinhado à esquerda |
| 14-21 | 8 | data `AAAAMMDD` |
| 22-51 | 30 | nome do cliente, alinhado à esquerda |

**ITM — item (58 caracteres, um por linha)**

| Posição | Tamanho | Campo |
| --- | ---: | --- |
| 1-3 | 3 | literal `ITM` |
| 4-13 | 10 | SKU |
| 14-43 | 30 | descrição |
| 44-48 | 5 | quantidade, zeros à esquerda |
| 49-58 | 10 | preço unitário em centavos, zeros à esquerda |

**TOT — fechamento (18 caracteres)**

| Posição | Tamanho | Campo |
| --- | ---: | --- |
| 1-3 | 3 | literal `TOT` |
| 4-15 | 12 | total do pedido em centavos |
| 16-18 | 3 | quantidade de linhas de item |

Preço vai em centavos no arquivo pra não ter vírgula decimal no meio do posicional, que é o truque clássico desse formato. No JSON sai em reais (`4990` vira `49.9`).

## Validações

O parser não só fatia a linha: ele confere se o total do `TOT` bate com a soma dos itens e se a quantidade de itens confere. Se não bater, erro com a explicação. Também reclama de linha curta, campo numérico com letra, data inválida, registro desconhecido e arquivo sem HDR/TOT. Linha em branco no fim é ignorada porque arquivo gerado por sistema legado vive vindo assim.

Exemplo de saída:

```json
{
  "numero": "PED-001",
  "data": "2026-12-20",
  "cliente": "Loja Exemplo LTDA",
  "itens": [
    {"sku": "SKU-100", "descricao": "Camiseta basica M", "quantidade": 2,
     "preco_unitario": 49.9, "subtotal": 99.8}
  ],
  "total": 139.7
}
```

## Testes

```bash
python3 -m unittest -v
```

Os testes montam as linhas com o mesmo preenchimento do layout e cobrem o caminho feliz e os erros principais (total divergente, data inválida, registro desconhecido etc.).

Limitação: um pedido por arquivo. Arquivo com vários pedidos (HDR repetido) hoje dá erro de propósito; suportar isso seria o próximo passo se o layout pedisse.
