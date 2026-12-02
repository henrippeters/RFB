# Brasil · Receita Federal

Base de pesquisa tributária federal, organizada pelo emissor e pelo tema. Consulte o [catálogo inicial](catalogo.json) para abrir cada fonte. A data de consulta registra quando a referência foi localizada. A vigência e os efeitos devem ser apurados para o período de apuração e o dispositivo pesquisado.

| Área | Abrangência |
|---|---|
| Renda da pessoa física | IRPF, declaração anual, retenções, carnê-leão, ganhos de capital e rendimentos no exterior. Identificar exercício e ano-calendário. |
| Renda da pessoa jurídica | IRPJ e CSLL, lucro real, presumido e arbitrado, apuração, retenções e obrigações acessórias. |
| Reforma do consumo | CBS, IBS, Imposto Seletivo, transição, créditos e split payment. Identificar separadamente União, CGIBS e atos conjuntos. |
| Demais matérias da RFB | Tributos administrados pela Receita, previdência, aduana, arrecadação, cadastro e fiscalização. Cobertura histórica em construção. |
| Orientação administrativa | Soluções de consulta e divergência, pareceres, atos declaratórios e manuais, identificados por espécie e órgão. |

## Fontes e alcance inicial

A pesquisa começa no [Sistema Normas da Receita](https://normas.receita.fazenda.gov.br/sijut2consulta/consulta.action), com conferência no DOU. Para leis e decretos federais, use o texto do Planalto. A Receita pode regulamentar ou aplicar um diploma editado por outro órgão. O catálogo preserva essa autoria. A carga inicial reúne referências selecionadas e aponta para o inteiro teor hospedado pelos órgãos. A reconciliação exaustiva do histórico do SIJUT por espécie e ano está pendente.

Os três projetos em `tecnico/` acompanham a calculadora do regime regular, a do Simples Nacional e o gerador de DANFSe. São implementações de referência. Para obter o código das versões indicadas, clone com `git clone --recurse-submodules https://github.com/henrippeters/RFB.git`.

## Atualização

O agente diário do Codex consulta as fontes primárias, acompanha alterações, retificações e revogações e amplia a carga histórica. Cada alteração deve conservar o link, as datas disponíveis e o histórico da redação. Onde houver apenas referência, abra o documento oficial antes de citar. Consulte o histórico Git para reproduzir a pesquisa.
