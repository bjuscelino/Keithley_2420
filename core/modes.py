from __future__ import annotations

MODES = {
    "ivr": {
        "tab": "1. Varredura IVR",
        "folder": "IVR",
        "description": "Aplica tensão em varredura e mede corrente, resistência e tempo.",
        "source": "voltage",
        "plots": [("I × V", "Tensão (V)", "Corrente (mA)"), ("R × t", "Tempo (s)", "Resistência (Ω)"), ("I × t", "Tempo (s)", "Corrente (mA)")],
        "help": "A aba IVR executa uma varredura de tensão e mede a corrente em cada ponto. Ela é indicada para curvas I × V, histerese, retificação, polarização e estabilidade elétrica. Use compliance de corrente para proteger o filme e escolha 2 fios ou 4 fios conforme a resistência da amostra.",
    },
    "v_const": {
        "tab": "2. Tensão constante",
        "folder": "Tensao constante",
        "description": "Mantém tensão fixa e registra I × t e R × t.",
        "source": "voltage",
        "plots": [("I × t", "Tempo (s)", "Corrente (mA)"), ("R × t", "Tempo (s)", "Resistência (Ω)")],
        "help": "A aba de tensão constante aplica um valor fixo de tensão e acompanha a corrente ao longo do tempo. É adequada para relaxação, degradação, carregamento capacitivo, estabilidade e resposta eletrocrômica.",
    },
    "v_alt": {
        "tab": "3. Alternância V",
        "folder": "Alternancia V",
        "description": "Alterna dois níveis de tensão e registra resposta temporal.",
        "source": "voltage",
        "plots": [("I × V", "Tensão (V)", "Corrente (mA)"), ("I × t", "Tempo (s)", "Corrente (mA)"), ("V × t", "Tempo (s)", "Tensão (V)")],
        "help": "A aba de alternância troca continuamente entre dois níveis de tensão, como 0 V e 2 V ou -3 V e 3 V. Ela é útil para comutação, memória resistiva, reversibilidade e resposta cíclica do material.",
    },
    "i_const": {
        "tab": "4. Corrente constante",
        "folder": "Corrente constante",
        "description": "Mantém corrente fixa e registra V × t e R × t.",
        "source": "current",
        "plots": [("V × t", "Tempo (s)", "Tensão (V)"), ("R × t", "Tempo (s)", "Resistência (Ω)")],
        "help": "A aba de corrente constante aplica uma corrente definida e mede a tensão resultante. Ela deve ser usada com compliance de tensão bem ajustado, pois materiais de alta resistência podem elevar rapidamente a tensão.",
    },
    "rxt": {
        "tab": "5. R × T",
        "folder": "R x T",
        "description": "Mede resistência ao longo do tempo usando tensão de leitura controlada.",
        "source": "voltage",
        "plots": [("R × t", "Tempo (s)", "Resistência (Ω)"), ("I × t", "Tempo (s)", "Corrente (mA)")],
        "help": "A aba R × T mede a resistência ao longo do tempo usando uma tensão de leitura baixa. É indicada para estabilidade resistiva, deriva temporal e comparação entre resistência inicial e final.",
    },
    "cycle_iv": {
        "tab": "6. Ciclagem IV",
        "folder": "Ciclagem IV",
        "description": "Executa número definido de ciclos I–V para avaliar repetibilidade e histerese.",
        "source": "voltage",
        "plots": [("I × V", "Tensão (V)", "Corrente (mA)"), ("I × t", "Tempo (s)", "Corrente (mA)"), ("R × t", "Tempo (s)", "Resistência (Ω)")],
        "help": "A aba de ciclagem IV repete curvas I–V por um número definido de ciclos. Ela é indicada para fadiga, degradação, repetibilidade e evolução da histerese elétrica.",
    },
}
