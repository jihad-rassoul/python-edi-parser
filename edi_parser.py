"""Parser de arquivo posicional estilo EDI (layout de exemplo).

Lê um arquivo texto de largura fixa com registros HDR (cabeçalho),
ITM (itens) e TOT (total) e devolve um dict/JSON estruturado.

O layout é fictício, criado para este projeto de demonstração
(está documentado no README). Não é o layout de nenhuma empresa.
Só biblioteca padrão.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from decimal import Decimal

log = logging.getLogger(__name__)


class ErroDeLayout(Exception):
    """Arquivo fora do layout esperado."""


def _campo(linha, inicio, fim, numero_linha):
    if len(linha) < fim:
        raise ErroDeLayout(
            f"linha {numero_linha}: esperava pelo menos {fim} caracteres, "
            f"veio {len(linha)}"
        )
    return linha[inicio:fim]


def _inteiro(texto, numero_linha, campo):
    try:
        return int(texto)
    except ValueError:
        raise ErroDeLayout(
            f"linha {numero_linha}: campo {campo} deveria ser numérico, veio {texto!r}"
        ) from None


def parse(texto):
    """Converte o conteúdo do arquivo em dict.

    Levanta ErroDeLayout se algo estiver fora do layout, incluindo
    quando o total do registro TOT não bate com a soma dos itens.
    """
    pedido = None
    itens = []
    total_declarado = None
    qtd_declarada = None

    for numero_linha, linha in enumerate(texto.splitlines(), start=1):
        if not linha.strip():
            continue  # linha em branco no fim do arquivo é comum, ignora
        tipo = linha[:3]

        if tipo == "HDR":
            if pedido is not None:
                raise ErroDeLayout(f"linha {numero_linha}: HDR duplicado")
            data_bruta = _campo(linha, 13, 21, numero_linha)
            try:
                data = datetime.strptime(data_bruta, "%Y%m%d").date().isoformat()
            except ValueError:
                raise ErroDeLayout(
                    f"linha {numero_linha}: data inválida {data_bruta!r} (esperado AAAAMMDD)"
                ) from None
            pedido = {
                "numero": _campo(linha, 3, 13, numero_linha).strip(),
                "data": data,
                "cliente": _campo(linha, 21, 51, numero_linha).strip(),
            }
        elif tipo == "ITM":
            quantidade = _inteiro(_campo(linha, 43, 48, numero_linha), numero_linha, "quantidade")
            preco_centavos = _inteiro(_campo(linha, 48, 58, numero_linha), numero_linha, "preco")
            itens.append(
                {
                    "sku": _campo(linha, 3, 13, numero_linha).strip(),
                    "descricao": _campo(linha, 13, 43, numero_linha).strip(),
                    "quantidade": quantidade,
                    # dinheiro em centavos no arquivo, reais no JSON
                    "preco_unitario": float(Decimal(preco_centavos) / 100),
                    "subtotal": float(Decimal(quantidade * preco_centavos) / 100),
                }
            )
        elif tipo == "TOT":
            total_declarado = Decimal(_inteiro(_campo(linha, 3, 15, numero_linha), numero_linha, "total")) / 100
            qtd_declarada = _inteiro(_campo(linha, 15, 18, numero_linha), numero_linha, "qtd_itens")
        else:
            raise ErroDeLayout(f"linha {numero_linha}: tipo de registro desconhecido {tipo!r}")

    if pedido is None:
        raise ErroDeLayout("arquivo sem registro HDR")
    if not itens:
        raise ErroDeLayout("arquivo sem itens (ITM)")
    if total_declarado is None:
        raise ErroDeLayout("arquivo sem registro TOT")

    # Soma em Decimal a partir dos centavos: float somando 0.1+0.2 erra
    # no último centavo e rejeitaria arquivo válido (ou aceitaria inválido).
    total_calculado = sum(
        (Decimal(str(i["subtotal"])) for i in itens), Decimal("0")
    )
    if total_calculado != total_declarado:
        raise ErroDeLayout(
            f"total não confere: TOT diz {total_declarado:.2f}, "
            f"soma dos itens dá {total_calculado:.2f}"
        )
    if qtd_declarada != len(itens):
        raise ErroDeLayout(
            f"quantidade de itens não confere: TOT diz {qtd_declarada}, "
            f"arquivo tem {len(itens)}"
        )

    log.info("pedido %s parseado: %d itens, total %s", pedido["numero"], len(itens), total_calculado)
    return {**pedido, "itens": itens, "total": float(total_calculado)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Converte arquivo EDI posicional para JSON.")
    parser.add_argument("arquivo", help="arquivo texto no layout do README")
    parser.add_argument("--saida", help="arquivo JSON de saída (padrão: terminal)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s", stream=sys.stderr)

    try:
        with open(args.arquivo, encoding="utf-8") as f:
            resultado = parse(f.read())
    except OSError as e:
        print(f"Erro ao abrir o arquivo: {e}", file=sys.stderr)
        return 1
    except ErroDeLayout as e:
        print(f"Erro de layout: {e}", file=sys.stderr)
        return 1

    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print(f"JSON salvo em {args.saida}")
    else:
        print(texto, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
