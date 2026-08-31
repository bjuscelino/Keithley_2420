# KEITHLEY Organic Thin-Film Analyzer — Keithley 2420

Interface Python para aquisição com Keithley 2420, organizada por abas funcionais.

## Download para Windows

Na página **Releases** do GitHub, baixe `KEITHLEY_OTA_v2.0.0_Windows.zip`, extraia o arquivo e execute `KEITHLEY_OTA_v2.0.0.exe`. Não é necessário instalar Python. O Windows pode exibir um aviso por o executável ainda não possuir assinatura digital comercial.

Versão atual: **v2.0.0**.

## Executar

No Windows, use:

```bat
executar_programa.bat
```

Ou execute manualmente:

```bash
pip install -r requirements.txt
python main.py
```

## Gerar o executável

Execute `build_exe.bat`. O build usa PyInstaller, aplica o ícone de `assets/keithley_ota.ico` e gera um executável único em `dist/`.

## Organização da interface

- **MEASURE**: tensão, corrente e resistência em 2 ou 4 fios. Cada subaba mantém, somente em memória, seus próprios pontos, tabela e gráfico. Os dados podem ser copiados como TXT e o gráfico pode ser salvo manualmente; não há salvamento automático nessa área. A saída é desligada automaticamente após cada leitura.
- **SOURCE**: reúne Varredura IVR, Tensão constante, Alternância V, Corrente constante, R x T e Ciclagem IV.

Em **SOURCE**, cada modo abre com apenas o gráfico principal. O usuário pode trocar o gráfico exibido ou selecionar vários em **Escolher gráficos...**. O bloco de salvamento permite ativar/desativar a gravação, escolher a pasta, informar um nome simples e selecionar TXT ou CSV; modo, data e hora são acrescentados automaticamente.

A janela usa a área útil do monitor para definir o tamanho inicial, reduz elementos secundários em larguras menores e mantém parâmetros em painéis roláveis para funcionar em diferentes resoluções.

Os comandos internos também ficam separados entre `core/source.py` (aplicação) e `core/measure.py` (leitura e cálculo). Somente uma operação pode usar o instrumento por vez.

## Salvamento automático

A pasta padrão agora é:

```text
Documents/KEITHLEY_OTA
```

Cada módulo salva em uma subpasta própria, por exemplo:

```text
Documents/KEITHLEY_OTA/IVR
Documents/KEITHLEY_OTA/Tensao constante
Documents/KEITHLEY_OTA/Alternancia V
Documents/KEITHLEY_OTA/Corrente constante
Documents/KEITHLEY_OTA/R x T
Documents/KEITHLEY_OTA/Ciclagem IV
```

Se o usuário não alterar a saída, o arquivo é criado automaticamente nessa estrutura. O salvamento permanece incremental: o arquivo é aberto no início da aquisição e cada ponto é gravado imediatamente.

## Interface

O botão **Ajuda da aba** fica no canto superior direito da janela. Ele mostra a explicação da aba atualmente selecionada.

Cada modo SOURCE abre com somente o gráfico principal. A opção **Exibir** permite trocar o gráfico, mostrar todos ou usar **Escolher gráficos...** para selecionar combinações como I × t, R × t ou V × t.

O log técnico continua oculto por padrão e pode ser aberto pelo botão **Mostrar log**.

## Comunicação

A comunicação com o Keithley 2420 utiliza porta serial RS-232, normalmente em 19200 baud, 8 bits, sem paridade e um bit de parada. Use **Testar *IDN?** para validar a porta antes de iniciar uma aquisição. Em conexões USB–Serial, instale o driver do adaptador caso a porta COM não apareça.

## Segurança operacional

- Confira a ligação da amostra e a seleção entre 2 e 4 fios.
- Configure compliance de corrente ou tensão adequada antes de ligar a saída.
- Comece com valores conservadores.
- Use **Saída OFF** ao terminar ou interromper o experimento.
- Não deixe a saída ligada sem supervisão.

O software auxilia no controle, mas a configuração e a segurança experimental permanecem sob responsabilidade do operador.

## Licença

Distribuído sob a licença [GPL-3.0](LICENSE).
