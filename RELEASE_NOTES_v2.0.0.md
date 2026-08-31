# KEITHLEY Organic Thin-Film Analyzer v2.0.0

Aplicativo Windows para controle, aquisição e visualização de medidas com o SourceMeter Keithley 2420 por comunicação serial RS-232.

## Destaques

- Interface reorganizada em **MEASURE** e **SOURCE**.
- Medições rápidas de tensão, corrente e resistência em 2 ou 4 fios.
- Histórico independente com tabela e gráfico nas abas de medição.
- Modos de tensão constante, corrente constante, alternância, R × T, varredura e ciclagem I–V.
- Cálculo de resistência usando tensão e corrente realmente medidas, inclusive quando a compliance atua.
- Salvamento incremental em TXT ou CSV nos modos SOURCE.
- Seleção dos gráficos exibidos e nomes personalizados para título e eixos.
- Interface responsiva para diferentes resoluções.
- Ícone próprio e executável único para Windows.

## Instalação

1. Baixe `KEITHLEY_OTA_v2.0.0_Windows.zip`.
2. Extraia o conteúdo para uma pasta local.
3. Execute `KEITHLEY_OTA_v2.0.0.exe`.
4. Conecte o Keithley 2420 pela porta serial e use **Testar *IDN?**.

## Observações

- Sistema de destino: Windows 10 ou Windows 11, 64 bits.
- O executável não possui assinatura digital comercial; o Windows SmartScreen pode solicitar confirmação na primeira execução.
- Antes de aplicar tensão ou corrente, confira os limites de compliance para proteger a amostra e o equipamento.
