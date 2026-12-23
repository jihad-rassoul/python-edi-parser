import unittest

from edi_parser import ErroDeLayout, parse


def hdr(numero="PED-001", data="20261220", cliente="Loja Exemplo LTDA"):
    return f"HDR{numero:<10}{data}{cliente:<30}"


def itm(sku="SKU-100", descricao="Camiseta basica M", qtd=2, preco_centavos=4990):
    return f"ITM{sku:<10}{descricao:<30}{qtd:05d}{preco_centavos:010d}"


def tot(total_centavos=13970, qtd_itens=2):
    return f"TOT{total_centavos:012d}{qtd_itens:03d}"


ARQUIVO_OK = "\n".join(
    [hdr(), itm(), itm("SKU-200", "Bone aba reta", 1, 3990), tot()]
)


class TestParse(unittest.TestCase):
    def test_arquivo_valido(self):
        pedido = parse(ARQUIVO_OK)
        self.assertEqual(pedido["numero"], "PED-001")
        self.assertEqual(pedido["data"], "2026-12-20")
        self.assertEqual(pedido["cliente"], "Loja Exemplo LTDA")
        self.assertEqual(len(pedido["itens"]), 2)
        self.assertEqual(pedido["itens"][0]["preco_unitario"], 49.90)
        self.assertEqual(pedido["itens"][0]["subtotal"], 99.80)
        self.assertEqual(pedido["total"], 139.70)

    def test_linha_em_branco_no_fim_e_ignorada(self):
        self.assertEqual(parse(ARQUIVO_OK + "\n\n")["total"], 139.70)

    def test_total_divergente_e_erro(self):
        texto = "\n".join([hdr(), itm(), tot(total_centavos=99999, qtd_itens=1)])
        with self.assertRaises(ErroDeLayout) as ctx:
            parse(texto)
        self.assertIn("total não confere", str(ctx.exception))

    def test_qtd_itens_divergente_e_erro(self):
        texto = "\n".join([hdr(), itm(), tot(total_centavos=9980, qtd_itens=5)])
        with self.assertRaises(ErroDeLayout):
            parse(texto)

    def test_registro_desconhecido(self):
        with self.assertRaises(ErroDeLayout):
            parse(ARQUIVO_OK + "\nXYZqualquer coisa")

    def test_sem_hdr(self):
        with self.assertRaises(ErroDeLayout):
            parse("\n".join([itm(), tot()]))

    def test_data_invalida(self):
        texto = "\n".join([hdr(data="20261340"), itm(), tot()])
        with self.assertRaises(ErroDeLayout):
            parse(texto)

    def test_linha_curta_demais(self):
        with self.assertRaises(ErroDeLayout):
            parse("HDRPED-001\n" + itm() + "\n" + tot())

    def test_campo_numerico_com_letra(self):
        linha_ruim = f"ITM{'SKU-100':<10}{'Camiseta':<30}0000A{4990:010d}"
        texto = "\n".join([hdr(), linha_ruim, tot()])
        with self.assertRaises(ErroDeLayout):
            parse(texto)


if __name__ == "__main__":
    unittest.main()
