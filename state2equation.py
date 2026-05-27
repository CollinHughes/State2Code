import math
from itertools import product


# ---------------------------------
# Equation Generation
# ---------------------------------

def generate_equations(states, inputs):

    Q = math.ceil(math.log2(len(states)))

    # -------------------------
    # State Binary Encoding
    # -------------------------

    state_codes = {}

    for i, state in enumerate(states):

        state_codes[state.name] = format(
            i,
            f"0{Q}b"
        )

    # -------------------------
    # Variable Names
    # -------------------------

    state_variables = []

    for i in reversed(range(Q)):

        state_variables.append(f"Q{i}")

    input_names = []

    for input_signal in inputs:

        input_names.append(input_signal.name)

    variables = state_variables + input_names

    # -------------------------
    # Equation Storage
    # -------------------------

    equations = {}

    for i in reversed(range(Q)):

        equations[f"Q{i}*"] = []

    # -------------------------
    # Build Truth Table
    # -------------------------

    for state in states:

        for values in product(
            [0, 1],
            repeat=len(inputs)
        ):

            inputs_dict = {}

            for i in range(len(inputs)):

                inputs_dict[
                    input_names[i]
                ] = values[i]

            next_state = get_next_state(
                state,
                inputs_dict
            )

            current_bits = state_codes[
                state.name
            ]

            next_bits = state_codes[
                next_state.name
            ]

            input_bits = "".join(
                str(v) for v in values
            )

            combined_bits = (
                current_bits +
                input_bits
            )

            for bit_index in range(Q):

                if next_bits[bit_index] == "1":

                    equations[
                        f"Q{Q-1-bit_index}*"
                    ].append(combined_bits)

    # -------------------------
    # Simplify Equations
    # -------------------------

    final_equations = {}

    for equation_name in equations:

        simplified = simplify_fully(
            equations[equation_name]
        )

        expression_terms = []

        for term in simplified:

            expression_terms.append(
                term_to_expression(
                    term,
                    variables
                )
            )

        expression = " + ".join(
            expression_terms
        )

        final_equations[
            equation_name
        ] = expression

    return final_equations


# ---------------------------------
# FSM Simulation
# ---------------------------------

def get_next_state(
    current_state,
    inputs_dict
):

    for transition in current_state.transitions:

        trigger_name = transition.trigger.name

        if (
            inputs_dict[trigger_name]
            == transition.equals
        ):

            return transition.target

    return current_state


# ---------------------------------
# Boolean Simplification
# ---------------------------------

def combine_terms(a, b):

    differences = 0

    result = ""

    for i in range(len(a)):

        if a[i] != b[i]:

            differences += 1

            result += "-"

        else:

            result += a[i]

    if differences == 1:

        return result

    return None


def simplify_once(terms):

    new_terms = []

    used = set()

    for i in range(len(terms)):

        for j in range(i + 1, len(terms)):

            combined = combine_terms(
                terms[i],
                terms[j]
            )

            if combined is not None:

                new_terms.append(combined)

                used.add(i)

                used.add(j)

    for i in range(len(terms)):

        if i not in used:

            new_terms.append(terms[i])

    return list(set(new_terms))


def simplify_fully(terms):

    previous = []

    current = list(set(terms))

    while previous != current:

        previous = sorted(current)

        current = simplify_once(current)

        current = sorted(
            list(set(current))
        )

    return current


def term_to_expression(
    term,
    variables
):

    pieces = []

    for i in range(len(term)):

        if term[i] == "-":

            continue

        elif term[i] == "1":

            pieces.append(
                variables[i]
            )

        else:

            pieces.append(
                variables[i] + "'"
            )

    if len(pieces) == 0:

        return "1"

    return "".join(pieces)