# KEITHLER Organic Thin-Film Analyzer

**KEITHLER Organic Thin-Film Analyzer** é um software de controle, aquisição e organização de dados desenvolvido para medições elétricas com a fonte-medidor **Keithley 2420**, com foco na caracterização de filmes finos orgânicos.

O programa utiliza comunicação serial por porta COM, possui interface gráfica em Python e organiza as rotinas experimentais em módulos independentes, permitindo executar varreduras elétricas, medições temporais, ciclagem e acompanhamento gráfico em tempo real.

---

## Visão geral

O KEITHLER Organic Thin-Film Analyzer foi desenvolvido para facilitar a aquisição de dados em experimentos envolvendo dispositivos orgânicos, filmes finos, estruturas resistivas, amostras eletrocrômicas e sistemas que exigem controle simultâneo de tensão, corrente e tempo.

A proposta central do programa é oferecer uma interface simples para operação da Keithley 2420, mantendo recursos essenciais de segurança, como controle de compliance, desligamento da saída do instrumento e salvamento incremental dos dados.

---

## Principais recursos

O programa inclui os seguintes recursos:

* Controle da Keithley 2420 por comunicação serial em porta COM.
* Teste de comunicação por comando `*IDN?`.
* Varredura IVR com aplicação de tensão e leitura de corrente.
* Medição de tensão constante ao longo do tempo.
* Medição de corrente constante ao longo do tempo.
* Alternância entre dois níveis de tensão.
* Medição de resistência em função do tempo.
* Ciclagem IV programada.
* Medição em 2 fios e 4 fios.
* Fator de correção para medições em 4 pontas.
* Controle de compliance de corrente e tensão.
* Configuração de NPLC.
* Autorange.
* Seleção dos gráficos exibidos.
* Personalização do título e dos nomes dos eixos dos gráficos.
* Gráficos em tempo real.
* Painel de leitura com valor atual, média, mínimo, máximo e desvio.
* Salvamento automático ponto a ponto em TXT ou CSV.
* Organização automática dos arquivos por módulo de aquisição.
* Botão global de `Saída OFF`.
* Log técnico oculto por padrão, com opção de exibição.
* Botões de ajuda, copyright e orientação sobre drivers.

---

## Módulos de aquisição

### Varredura IVR

O módulo **Varredura IVR** aplica uma sequência de tensões na amostra e mede a corrente correspondente. A partir dos valores de tensão e corrente, o programa calcula a resistência elétrica.

Esse modo é indicado para obtenção de curvas **I × V**, análise de histerese, retificação, condução elétrica, estabilidade e resposta de filmes finos sob varredura de potencial.

### Tensão constante

O módulo **Tensão constante** mantém uma tensão fixa aplicada à amostra e registra a corrente ao longo do tempo.

Esse modo é adequado para estudos de estabilidade temporal, relaxação elétrica, carregamento capacitivo, degradação e resposta lenta de materiais orgânicos ou eletrocrômicos.

### Corrente constante

O módulo **Corrente constante** aplica uma corrente fixa e mede a tensão resultante ao longo do tempo.

Essa rotina é útil quando o experimento exige controle da corrente aplicada. Recomenda-se utilizar limite de tensão adequado para evitar danos à amostra.

### Alternância V

O módulo **Alternância V** alterna automaticamente entre dois níveis de tensão definidos pelo usuário, registrando a resposta elétrica da amostra durante os ciclos.

Esse modo pode ser utilizado em estudos de comutação, reversibilidade, memória resistiva, resposta eletrocrômica e estabilidade cíclica.

### R × T

O módulo **R × T** registra a resistência da amostra em função do tempo. A resistência pode ser obtida a partir da relação entre tensão e corrente medidas, com possibilidade de aplicar fator de correção para medições em 4 pontas.

### Ciclagem IV

O módulo **Ciclagem IV** executa ciclos repetidos de varredura I–V, permitindo avaliar repetibilidade, fadiga elétrica, evolução da histerese e estabilidade da amostra ao longo de múltiplos ciclos.

---

## Salvamento dos dados

O programa utiliza salvamento incremental. Isso significa que o arquivo de saída é criado no início da aquisição e atualizado ponto a ponto durante a medição.

Essa estratégia reduz o risco de perda de dados em caso de falha de comunicação, travamento do programa, fechamento inesperado ou queda de energia.

Por padrão, os dados são salvos em:

```text
Documents/KEITHLER_OTA
```

Cada módulo possui sua própria subpasta, por exemplo:

```text
Documents/KEITHLER_OTA/IVR
Documents/KEITHLER_OTA/Tensao constante
Documents/KEITHLER_OTA/Alternancia V
Documents/KEITHLER_OTA/Corrente constante
Documents/KEITHLER_OTA/R x T
Documents/KEITHLER_OTA/Ciclagem IV
```

O usuário pode alterar a pasta de saída diretamente na interface.

---

## Comunicação com o instrumento

A comunicação com a Keithley 2420 é feita por porta serial COM.

Para uso via serial, não é necessário instalar NI-VISA. O NI-VISA seria necessário apenas em situações específicas, como comunicação por GPIB, dependendo da interface utilizada.

Caso a porta COM não apareça no Windows, recomenda-se instalar o driver correspondente ao conversor USB-Serial utilizado no computador.

Configurações típicas de comunicação:

```text
Baud: 19200
Data bits: 8
Parity: None
Stop bits: 1
Flow control: None
Timeout: configurável na interface
```

---

## Instalação pelo release

Na página de releases do GitHub, baixe o arquivo:

```text
Instalar_KEITHLER_OTA.zip
```

Extraia o conteúdo em uma pasta local e execute:

```text
instalar_KEITHLER_OTA.bat
```

O instalador cria a pasta do programa em:

```text
%LOCALAPPDATA%\Programs\KEITHLER_OTA
```

Também é criado um atalho na Área de Trabalho.

---

## Execução pelo código-fonte

Também é possível executar o programa diretamente pelo Python.

### Requisitos

* Windows.
* Python 3.10 ou superior.
* Porta serial COM disponível.
* Keithley 2420 conectada ao computador.

### Instalação das dependências

No terminal, dentro da pasta do projeto, execute:

```bash
pip install -r requirements.txt
```

### Execução

Depois de instalar as dependências, execute:

```bash
python main.py
```

Também é possível usar o arquivo:

```text
executar_programa.bat
```

---

## Estrutura do projeto

A estrutura principal do projeto é organizada da seguinte forma:

```text
KEITHLER_OTA
├── assets
│   └── icon.ico
├── core
│   ├── comunicação com o instrumento
│   ├── rotinas de aquisição
│   └── salvamento de dados
├── ui
│   ├── interface principal
│   ├── abas dos módulos
│   └── componentes visuais
├── main.py
├── requirements.txt
├── executar_programa.bat
├── compilar_instalador_offline.bat
├── icon.ico
└── README.md
```

A estrutura exata pode variar conforme a versão, mas a separação geral entre interface, núcleo de comunicação e arquivos auxiliares deve ser mantida.

---

## Compilação e instalador offline

O projeto pode ser compilado com PyInstaller por meio do arquivo:

```text
compilar_instalador_offline.bat
```

Esse script cria um ambiente de compilação, baixa as dependências necessárias, empacota o programa e gera uma pasta de instalação offline.

A pasta gerada contém o executável, os arquivos auxiliares e os pacotes necessários para instalação sem nova conexão com a internet.

---

## Segurança operacional

A Keithley 2420 pode operar com níveis de tensão e corrente capazes de danificar amostras ou oferecer risco ao usuário. Antes de iniciar qualquer aquisição, recomenda-se:

* Verificar a ligação elétrica da amostra.
* Confirmar se o modo 2 fios ou 4 fios está correto.
* Definir limites de compliance adequados.
* Conferir a polaridade dos cabos.
* Usar valores iniciais conservadores.
* Utilizar o botão `Saída OFF` ao finalizar ou interromper medições.
* Evitar deixar a saída do instrumento ligada sem supervisão.

O software auxilia no controle do instrumento, mas a responsabilidade pela configuração experimental permanece com o operador.

---

## Licença

Este projeto está licenciado sob os termos da licença **GPL-3.0**.

Isso significa que o código pode ser usado, estudado, modificado e redistribuído, desde que os termos da GPL-3.0 sejam respeitados.

---

## Créditos

Desenvolvido no contexto do projeto **KEITHLER Organic Thin-Film Analyzer**, com foco em aquisição elétrica automatizada para caracterização de filmes finos orgânicos utilizando a Keithley 2420.

---

## Observação final

Este software foi desenvolvido para fins acadêmicos, experimentais e laboratoriais. Recomenda-se validar os resultados obtidos com procedimentos independentes, especialmente antes de utilizar os dados em relatórios técnicos, publicações científicas ou rotinas críticas de laboratório.
