"""Purpose-based method references for the Math Analysis study guide."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class _Method:
    sections: tuple[str, ...]
    signals: str
    reference: str


# Use published guide IDs here. Specific signals precede broader families such as
# "derivative", which also appear in questions about Taylor or curve sketching.
_METHODS = (
    _Method(
        ("s-5-4",),
        r"partial differential equations?|pdes?|heat equation|wave equation|partielle differentialgleichung\w*|ecuaci[oó]n en derivadas parciales",
        "To recognize a PDE, identify the dependent function and its independent variables, then find the highest "
        "partial derivative. For example, u_t = k u_xx is second order in total order and first order in time. "
        "To test a candidate, compute the named partials and substitute into the equation and any separately "
        "given initial or boundary data. A time evolution equation and its conditions play different roles.",
    ),
    _Method(
        (),
        r"separab(?:le|les|ility)|separation of variables|variablentrennung|trennbar\w*|separaci[oó]n de variables",
        "A first-order equation is separable if it can be written as y′ = g(x)h(y). First check each root "
        "h(c)=0 in the original equation for a constant solution y=c. On intervals where h(y)≠0, "
        "integrate ∫dy/h(y)=∫g(x)dx+C. If the equation is linear, normalize it to y′ + p(x)y = q(x) "
        "where the leading coefficient is nonzero. On an interval of continuity for p and q, the integrating "
        "factor μ = e^(∫p(x)dx) gives (μy)′ = μq. Both methods work when the linear equation also separates, "
        "as in y′ = k(y−c). Division by y−c there omits the equilibrium y=c. Use any initial condition "
        "and check the result and its interval in the original equation.",
    ),
    _Method(
        ("s-5-3",),
        r"non[ -]?homogeneous|inhomogeneous|integrating factor|variation of (?:parameters|constants)|remaining capacity|"
        r"forced ode|forcing term|undetermined coefficients|inhomogen\w*|no homog[eé]ne[ao]s?",
        "For y′ + p(x)y = q(x) on an interval where p and q are continuous, choose μ = e^(∫p(x) dx). "
        "The normalized left side multiplied by μ becomes (μy)′, so integrate μq and divide by μ. "
        "Alternatively add one particular solution to the homogeneous family. With constant p and a forcing "
        "term suited to undetermined coefficients, choose a trial shape and multiply by x if it overlaps the "
        "homogeneous solution. For y′ = k(K−y) with constant k and K, "
        "solve for y−K to obtain y = K + Ce^(−kx). This approaches K as x grows when k > 0. "
        "Use the given initial value to determine C and verify it in the original equation.",
    ),
    _Method(
        ("s-5-2",),
        r"homogeneous (?:differential|ode)|homogeneous\b.*\bfirst[ -]order|first[ -]order\b.*\bhomogeneous|"
        r"y\s*=\s*0\s+(?:an?\s+)?equilibrium|"
        r"homogen\w* differentialgleichung\w*|ecuaci[oó]n\s+(?:lineal\s+)?homog[eé]nea",
        "For y′ + p(x)y = 0 with continuous p, write y = Ce^(−∫p(x) dx). Separation on y ≠ 0 gives "
        "∫dy/y = ln|y| and leaves y = 0 to check separately. C may be zero or negative. "
        "Use a supplied y(x₀)=y₀ to choose C, keeping the sign in the normalized equation. "
        "A nonzero forcing term requires a different solution formula.",
    ),
    _Method(
        ("s-5-1",),
        r"odes?|ordinary differential equations?|differential equations?|initial[ -]value (?:problem|condition)s?|"
        r"(?:solve|classify)\b.{0,80}\by\s*['′]\s*(?==|[+-])|differentialgleichung\w*|ecuaciones diferenciales|ecuaci[oó]n diferencial",
        "For classification, identify the unknown function and independent variable. Order is the highest derivative present. "
        "A linear ODE has y and its derivatives only to the first power with no products of those quantities, "
        "and coefficients may depend on the independent variable. After normalization to y′ + p(x)y = q(x), "
        "q=0 selects the homogeneous method and q≠0 the forced method. Normalize only where the leading "
        "coefficient is nonzero. An initial condition specifies which solution values or derivatives must match.",
    ),
    _Method(
        ("s-4-3",),
        r"solids? of revolution|(?:volume|surface)\b.*\b(?:rotat\w*|revolv\w*)|axis of rotation|"
        r"washers?|dis[ck] (?:method|formula)|arc length|(?:lateral|curved) (?:surface|area)|"
        r"revolutionsk[oö]rper|bogenl[aä]nge|"
        r"s[oó]lidos? de revoluci[oó]n|longitud de arco",
        "Begin with the axis, interval and distances to the axis. For volume by perpendicular slices, integrate "
        "π(R²−r²) with outer and inner radii R ≥ r ≥ 0, using r=0 for a disk. For y=f(x) on [a,b], "
        "arc length is ∫√(1+f′(x)²) dx and surface area of rotation about a horizontal axis is "
        "∫2π·radius·√(1+f′(x)²) dx for a smooth graph generating the surface once. "
        "For rotation about y=c, the distance from a point on the graph is |f(x)−c|. "
        "If a slice crosses the axis, its inner radius is zero. In an integral over x, dx is the increment "
        "along the x-axis, while the radius measures perpendicular distance. Surface area and volume have different units. "
        "To recover a missing radius, height, or endpoint from a given volume or arc length, set up the definite "
        "integral equation, isolate the unknown parameter, and verify the sign and unit against the geometry.",
    ),
    _Method(
        ("s-4-2",),
        r"fundamental theorem(?: of calculus)?|ftc|definite integrals?|signed (?:area|integral)|"
        r"area (?:between|under) (?:the )?(?:curves?|graphs?|functions?)|"
        r"(?:upper|lower|variable) (?:bound|limit)s?\b.*\b(?:integrals?|derivatives?)|"
        r"(?:integrals?|derivatives?)\b.*\b(?:upper|lower|variable) (?:bound|limit)s?|"
        r"bestimmte[sr]? integral|integral definida|teorema fundamental",
        "Given a continuous f and fixed bounds, evaluate ∫ₐᵇf = F(b)−F(a) using an antiderivative F. "
        "For definite substitution in the chain-rule form f(g(x))g′(x), evaluate F(g(b))−F(g(a)). "
        "Use the transformed endpoints in order. This identity does not require g to be one-to-one. "
        "Matching transformed endpoints give zero signed integral on the full interval. "
        "Reverse bounds to reverse the sign. For geometric area, split where f changes sign or the bounding curves "
        "cross, then integrate the nonnegative height on each piece. For a varying upper bound g(x), "
        "d/dx ∫ₐᵍ⁽ˣ⁾ f(t)dt = f(g(x))g′(x) where f is continuous and g is differentiable. "
        "If both bounds vary, also subtract the lower-bound contribution. "
        "To recover a missing integration bound or constant factor from a given definite integral value, solve "
        "F(b)−F(a)=I for the unknown and verify both the interval order and integrand continuity.",
    ),
    _Method(
        ("s-4-1",),
        r"indefinite integrals?|antiderivatives?|integration by parts|(?:u[ -]?)?substitution\b.*\bintegr\w*|"
        r"integr\w*\b.*\bsubstitution|stammfunktion\w*|integral indefinida|antiderivada\w*|"
        r"integrals?|integrat(?:e|es|ing|ion)",
        "For a sum, integrate term by term. For x^m, use x^(m+1)/(m+1)+C where the powers are defined and "
        "m≠−1. Use ln|x|+C for m=−1 on intervals avoiding zero. For a composition with its inner derivative present "
        "up to a factor, set u=g(x) and du=g′(x)dx. Without that factor, the direct chain-rule pattern fails. "
        "The substitution can still be valid if all remaining x terms can be expressed in u on a suitable branch. "
        "In a comparison table, label the matching derivative as the condition for the direct shortcut used here. "
        "Avoid stating it as a requirement for substitution in general. "
        "For a product with one factor simplified by differentiation "
        "and the other easy to integrate, use ∫u dv=uv−∫v du if it simplifies the remaining integral. "
        "If the same integrand can be expanded into a short polynomial or treated by substitution, show the "
        "algebra and the transformed differential separately, then compare the antiderivatives up to a constant. "
        "For definite substitution, transform both bounds or return to x before applying the original bounds. "
        "Differentiate the result and recover the original integrand on the interval.",
    ),
    _Method(
        ("s-3-5",),
        r"partial (?:derivatives?|differentiation)|gradient|partielle ableitung\w*|derivadas? parciales?|∂\w*",
        "To find ∂f/∂x, vary x and hold the other independent inputs fixed. For ∂f/∂y, hold x and the other inputs "
        "fixed. Read the result as output units per unit change in the selected input. Use the chain rule within "
        "expressions that depend on the active variable. For mixed partials, compute in the order requested. "
        "Continuous second partials in a neighborhood allow equality of the two mixed orders.",
    ),
    _Method(
        ("s-3-4",),
        r"curve sketch\w*|critical (?:point|number)s?|stationary points?|inflection|concavi\w*|"
        r"(?:local|absolute|global) (?:maxim\w*|minim\w*|extrem\w*)|extrema|asymptot\w*|"
        r"kurvendiskussion|wendepunkt\w*|inflexi[oó]n|puntos? cr[ií]ticos?",
        "For a curve sketch or extrema, start from the domain. Use limits for endpoint and asymptote behavior. "
        "Check interior domain points where f′=0 or is undefined, plus included endpoints for absolute extrema "
        "on a closed interval. A sign change + to − in f′ gives a local maximum, − to + a local minimum. "
        "At a stationary point f″>0 gives a local minimum and f″<0 a maximum. When f″=0 switch to sign checks. "
        "An inflection needs a change in concavity. Evaluate f to report graph coordinates.",
    ),
    _Method(
        ("s-3-3",),
        r"taylor|maclaurin|remainder (?:term|bound)|local polynomial (?:approximation|expansion)|polinomio de taylor",
        "Given center a and requested degree n, use Pₙ(x)=Σ[k=0 to n] f⁽ᵏ⁾(a)(x−a)^k/k!. "
        "At a=0 this is a Maclaurin polynomial. Evaluate every derivative at a and match the requested degree, "
        "including zero coefficients where relevant. With a bound M on |f⁽ⁿ⁺¹⁾| between a and x, under Taylor's "
        "theorem hypotheses the error is at most M|x−a|^(n+1)/(n+1)!. For a series claim, check convergence "
        "and that the remainder tends to zero to establish agreement with f.",
    ),
    _Method(
        ("s-3-2",),
        r"product rule|quotient rule|chain rule|differentiation rules?|derivative rules?|higher derivatives?|second derivative|inner (?:function|derivative)|"
        r"derivative of (?:an? )?(?:product|quotient|composition|composite|inverse)|"
        r"differentiat\w*\b.*\b(?:product|quotient|composition|composite)|"
        r"two derivatives|(?:differentiat\w*|derivative)\b.*\b(?:sin|cos|tan|ln)\s*(?=\()|"
        r"(?:produkt|quotienten|ketten)regel|regla (?:del producto|del cociente|de la cadena)",
        "Choose by the outer operation. For a product use (uv)′=u′v+uv′. For a quotient use "
        "(u/v)′=(u′v−uv′)/v² where v≠0. For a composition use (f∘g)′=(f′∘g)g′. Apply another rule inside "
        "each piece as needed. With a differentiable local inverse and nonzero f′ at the corresponding point, "
        "use (f⁻¹)′(y)=1/f′(f⁻¹(y)). Higher derivatives repeat differentiation. If showing several orders, "
        "check each against its preceding derivative. Preserve original domain restrictions "
        "and remember that multiplying two derivatives drops both product-rule terms.",
    ),
    _Method(
        ("s-3-1",),
        r"first derivative|difference quotient|power rule|tangent line|instantaneous (?:rate|slope)|"
        r"differentiat\w*|derivatives?|ableitung\w*|derivadas?",
        "To get slope at a point a from the definition, take lim[h→0](f(a+h)−f(a))/h if it exists. "
        "For polynomials the power rule gives d(x^m)/dx=mx^(m−1) for positive integer m, and constants "
        "give zero. Use derivative rules for composed or factored expressions. With a differentiable f, "
        "evaluate f′(a) for the slope and f(a) for the point in y=f(a)+f′(a)(x−a). "
        "At a corner or domain boundary check applicable one-sided slopes before claiming a derivative.",
    ),
    _Method(
        ("s-2-1", "P0.14", "P0.21"),
        r"inverse (?:function|mapping)s?|inverse of (?:±|√|[a-z]\s*\([^()]{1,24}\))|"
        r"invertible|biject\w*|inject\w*|surject\w*|horizontal line test|"
        r"function composition|domain (?:and|or) range|umkehrfunktion\w*|"
        r"funci[oó]n inversa|funciones inversas|inyectiv\w*|sobreyectiv\w*",
        "For composition, feed g(x) into f only where g(x) lies in the domain of f. For an inverse, first check "
        "that every value in the proposed inverse domain has exactly one preimage. Use a horizontal line test "
        "or a monotone domain restriction when appropriate. Solve y=f(x) for x on that domain, then exchange "
        "the input and output labels. The original range is the inverse domain. Check both compositions on "
        "their domains. A square root branch is fixed by the original domain. Check the boundary separately: "
        "its two signs coincide when the radicand is zero. If the original domain contains that vertex, give "
        "its value in the inverse and describe the excluded side with a strict inequality. A reciprocal answers a different question.",
    ),
    _Method(
        ("s-2-2", "P0.22"),
        r"log(?:arithm\w*|s)?|ln|change of base|exponential (?:growth|decay|functions?|equations?)|"
        r"(?:continuous|discrete) growth|exponentialfunktion\w*|funciones exponenciales|logaritm\w*",
        "For an isolated b^x=A with b>0, b≠1 and A>0, use x=log_b(A)=ln(A)/ln(b). For a real logarithm "
        "equation, record every original positive argument condition before applying product, quotient or power "
        "laws. The product law requires positive factors and does not apply to a sum. Check candidates against "
        "the original logs. For discrete relative growth use initial value × (1+r)^n. For continuous growth "
        "at constant proportional rate k use initial value × e^(kt). Keep units and time basis consistent.",
    ),
    _Method(
        ("s-2-3", "P0.22"),
        r"trig(?:onometric\w*|onometry)?|unit circle|reference angle|quadrant|double[ -]angle|"
        r"(?:sine|cosine|tangent) (?:functions?|equations?|values?)|"
        r"sin\s*(?=\()|cos\s*(?=\()|einheitskreis|trigonometr\w*|c[ií]rculo unitario",
        "For exact values, identify degrees or radians, then use reference angle and quadrant. Read the unit "
        "circle point as (cos θ,sin θ) and tan θ=sin θ/cos θ only when cos θ≠0. Use sin²θ+cos²θ=1 to "
        "find the missing magnitude and choose its sign from the quadrant. For trig equations, find solutions "
        "on one cycle, extend by the correct period and filter to the requested interval. "
        "For sin(2θ), use 2sin θ cos θ. The angle multiplier also changes the period.",
    ),
    _Method(
        ("s-1-2", "s-1-3", "P0.22"),
        r"(?:infinite|geometric|arithmetic|harmonic|telescoping) series|series convergence|converg\w*\b.*\bseries|"
        r"series\b.*\bconverg\w*|partial sums?|finite sums?|summation|running total|sigma notation|"
        r"(?:ratio|root|alternating series|divergence|term) test|p[ -]series|"
        r"geometrische reihe\w*|serie geom[eé]trica|sumas? parciales?|[∑Σ]\w*",
        "Use a term rule for one position and Sₙ=Σ[k=1 to n]aₖ for a cumulative total. For an arithmetic sum use "
        "n(a₁+aₙ)/2. For a geometric sum use a₁(1−q^n)/(1−q) when q≠1, or na₁ when q=1. "
        "For an infinite series, failure of aₙ→0 proves divergence and aₙ→0 alone leaves convergence open. "
        "A geometric series with a₁≠0 converges for |q|<1 to a₁/(1−q). At q=1 the sums are na₁, "
        "and at q=−1 they alternate between a₁ and 0. A zero seed gives the zero series under the recurrence. "
        "A p-series Σ1/n^p converges for p>1. "
        "Use partial sums for telescoping. Label finite sample values and the limit separately. Keep exact "
        "fractions and mark rounded decimals with an approximation sign. For a meaningful chart or illustration, "
        "state what it shows in words and name the axes. For alternating signs, check whether magnitudes eventually decrease to zero. "
        "For ratio or root tests, limit L<1 gives absolute convergence, "
        "L>1 divergence and L=1 is inconclusive. To shift a finite index, update both bounds and the summand.",
    ),
    _Method(
        ("s-1-3",),
        r"arithmetic (?:sequence|progression)s?|geometric (?:sequence|progression)s?|"
        r"(?:common difference|common ratio|nth term|first term|last term|geometric term|explicit rule|recursive rule)|"
        r"(?:arithmetische|geometrische) folgen?|sucesi[oó]n (?:aritm[eé]tica|geom[eé]trica)",
        "From a known term aₘ, use aₙ=aₘ+(n−m)d for a constant additive difference d, or "
        "aₙ=aₘq^(n−m) for a constant multiplier q and n>m. To step one place use aₙ₊₁=aₙ+d or "
        "aₙ₊₁=q aₙ. Use neighboring differences or nonzero-denominator ratios to test the pattern. "
        "For an arithmetic sequence, recover a₁=aₙ−(n−1)d or d=(aₙ−aₘ)/(n−m) when m≠n. "
        "To recover a position use n=1+(aₙ−a₁)/d with d≠0 and a permitted integer result. "
        "If d=0 all terms equal a₁. For geometric terms at n>m with aₘ≠0, recover q from q^(n−m)=aₙ/aₘ. "
        "An even gap may admit two real signs. Check the known terms and any additional conditions. If both "
        "nonzero signs fit, the actual value of the next term after a known nonzero term distinguishes them. "
        "Check whether a weaker observation, such as an increase from the known term, separates both candidates. "
        "A zero multiplier sends later terms to zero and makes later quotients undefined.",
    ),
    _Method(
        ("s-1-1",),
        r"sequences?|monoton\w*|one[ -]sided limits?|rational limits?|limit of|limits at infinity|"
        r"(?:find|compute|calculate|evaluate|take|what is|what's) (?:the )?limit|"
        r"converg\w*|grenzwert\w*|sucesiones|sucesi[oó]n|l[ií]mite\w*",
        "For sequence monotonicity compare aₙ₊₁−aₙ with zero. When every term is positive you can instead "
        "compare aₙ₊₁/aₙ with one. For a rational sequence or function limit at infinity, divide by the highest "
        "power in the denominator and keep the sign/direction. For a finite-point limit, try continuity on the "
        "expression's domain. If direct substitution gives 0/0, try factoring and cancelling on a punctured "
        "neighborhood, rationalizing, or comparing one-sided limits. For a bounded monotone sequence the "
        "limit exists. Monotonicity alone gives no finite limit guarantee. "
        "To find a cutoff N for a given tolerance ε>0, solve |aₙ−L|<ε for n, round up to a positive integer, "
        "and check that all later terms satisfy the bound.",
    ),
    _Method(
        ("P0.16", "P0.20"),
        r"quadratic\w*|discriminant|complet\w* the square|"
        r"polynomial factor\w*|quadratische gleichung\w*|ecuaci[oó]n cuadr[aá]tica|factorizaci[oó]n",
        "Put ax²+bx+c=0 with a≠0. If factors are easy to see, set each factor equal to zero. A rational root "
        "a/b can come from an integer linear factor bx−a, so fractional roots can still permit simple factoring. "
        "Complete the square to expose the vertex or reduce to (x−h)²=k. When coefficients are given, "
        "x=(−b±√(b²−4ac))/(2a) works over the reals for discriminant ≥0, with one distinct real "
        "root at zero. For a monic x²+px+q=0, use −p/2±√((p/2)²−q) under the same square-root condition. "
        "Factorization identities only give roots after the equation has zero on one side. "
        "To recover a missing coefficient from known roots r₁,r₂, use Vieta's relations r₁+r₂=−b/a and r₁r₂=c/a "
        "and substitute back into the original quadratic.",
    ),
    _Method(
        ("P0.14",),
        r"coordinate plane|ordered pairs?|function notation|read (?:a |the )?(?:coordinate|function value)",
        "Read (x,y) in input-then-output order. To find f(a), substitute a for every x or read the y-value "
        "above or below x=a on the graph. The input must lie in the domain. To find inputs with output b, "
        "solve f(x)=b or locate intersections with the horizontal line y=b, checking every allowed solution. "
        "The vertical line test checks whether a graph defines one output per input. The horizontal line test "
        "checks whether different inputs can give the same output.",
    ),
    _Method(
        ("P0.15",),
        r"(?:mixed foundation|foundations assessment) (?:review|recap|preparation|formula guide)",
        "For a requested review before the mixed prerequisite assessment, choose the method by the unknown. "
        "Use equal partitions for fractions, multiply change factors for successive percentages, and undo "
        "outer operations to isolate a variable. Check nonzero divisors, domain restrictions and original "
        "equations. Use an unrelated example for a review, and withhold the strategy and answer on an active "
        "independent assessment question.",
    ),
    _Method(
        ("P0.20",),
        r"difference of squares|binomial formulas?|perfect square trinomial|factori[sz]\w* (?:an? |the )?expression",
        "To factor an expression, look first for a common factor. Use a²−b²=(a−b)(a+b) for a difference "
        "of squares. Use a²±2ab+b²=(a±b)² when the outer terms are squares and the middle term has the "
        "matching magnitude and sign. Expand to verify. Use zero-product reasoning only when the factored "
        "expression is set equal to zero. If cancellation simplifies a fraction, retain every excluded input "
        "of the original denominator.",
    ),
    _Method(
        ("P0.22",),
        r"precalculus bridge (?:ii|2)",
        "For a general bridge review, choose by the unknown. Use a power to evaluate growth or a logarithm "
        "to recover an exponent, with a positive base other than 1 and a positive log argument. For a trig "
        "value use the unit circle, check angle units, and recover the sign from the quadrant. For a finite "
        "sum, identify the first and last index, then add the corresponding values. From integer index a "
        "through b≥a there are b−a+1 terms. "
        "An arithmetic pattern adds a constant difference, and a geometric pattern multiplies by a constant "
        "ratio. Use the named topic to narrow the next example.",
    ),
    _Method(
        ("P0.18",),
        r"systems? of (?:linear )?equations?|simultaneous equations?|(?:elimination|substitution) method|"
        r"substitution\b.*\belimination|elimination\b.*\bsubstitution|"
        r"gleichungssystem\w*|sistemas? de ecuaciones",
        "Given two linear equations, substitute when one variable is already isolated or easy to isolate. "
        "Eliminate when aligned coefficients can be made equal or opposite, then add or subtract the "
        "equations. Solve for the other variable and check both originals. An equation 0=c with c≠0 "
        "rules out a solution. If elimination gives 0=0 and the equations describe the same line, report "
        "that line's infinitely many solutions instead of one point.",
    ),
    _Method(
        ("P0.17",),
        r"inequalit\w*|interval notation|(?:(?:absolute value)\s+bound)|ungleichung\w*|desigualdad\w*",
        "For a linear inequality, add or subtract the same quantity on both sides. Multiplication or division "
        "by a negative number reverses the inequality. A symbolic multiplier with unknown sign needs cases. "
        "For an absolute value bound |x−a|<r with r>0, use a−r<x<a+r. For |x−a|>r, use the union "
        "of the two outside intervals. Decide endpoint inclusion from the original symbols and domain.",
    ),
    _Method(
        ("P0.12", "P0.13"),
        r"isolate (?:the )?(?:variable|unknown|subject)|rearrang\w* (?:the )?(?:equation|formula)|"
        r"rearrang\w* [a-z]\w*(?=\s*=)|"
        r"solve (?:a |the )?linear equation|balance (?:both sides|an equation)|"
        r"formel umstellen|despejar\w*",
        "For a single unknown, undo outer operations on both sides in reverse order. When the unknown "
        "appears in multiple terms, collect those terms and factor it out before dividing by its coefficient. "
        "State what must be nonzero before dividing. Preserve denominator restrictions when clearing fractions. "
        "Verify any computed value by substituting it into the original equation and checking both sides.",
    ),
    _Method(
        ("P0.10", "P0.11", "P0.20"),
        r"collect\w* like terms|like terms|expanded form|expand\w*\b.*\bbrackets|"
        r"distributive (?:law|property)|double brackets|algebraic expressions?|"
        r"ausmultiplizieren|t[eé]rminos semejantes|propiedad distributiva",
        "To expand, multiply every term inside the brackets by the outside factor, carrying signs. "
        "To factor, take out what every term shares and check it by distributing. Combine terms only if "
        "their variable factors and powers match. The distributive law applies to multiplication over "
        "a sum, so (a+b)²=(a+b)(a+b)=a²+2ab+b².",
    ),
    _Method(
        ("P0.7",),
        r"percentag\w*|percent|prozent\w*|porcenta\w*|\d+\s*%(?=\s|[.,?!]|$)",
        "For part and whole, multiply the whole by the fractional share. Recover a missing whole or share "
        "by dividing the part by the corresponding nonzero known factor. For change, define signed decimal "
        "r=(final−initial)/initial for initial≠0 and use final=initial×(1+r) for either direction. A positive "
        "discount magnitude d has r=−d. Recover the initial value by dividing by the nonzero multiplier 1+r. "
        "The relative change is a dimensionless rate reported in percent. Percentage points measure absolute "
        "differences between percentage rates. To scale by one retained point, set the original to 100% and "
        "divide the final amount by the number of retained points, then multiply by 100. In that calculation "
        "the retained share's scale does not change the unit of the discount rate. At 100% discount a zero "
        "final value fits every starting price and a nonzero final value fits none. Check recovery by applying the original changes "
        "in order. For successive changes, multiply the factors "
        "because each new rate acts on the current amount.",
    ),
    _Method(
        ("P0.19",),
        r"proportion\w*|unit rate|direct variation|inverse variation|scale factor|"
        r"ratios?|verh[aä]ltnis\w*|proporcion\w*|regla de tres",
        "For a unit rate divide corresponding quantities in a stated order with a nonzero denominator. "
        "For two quantities in direct proportion use y=kx, find k=y/x from a known x≠0 and use the "
        "same k for the target. For a ratio equality, keep the same units/order in both fractions and "
        "cross-multiply only after checking denominators. In inverse proportion use xy=k. "
        "A fixed starting charge or offset makes a linear relationship fail the direct-proportion test.",
    ),
    _Method(
        ("P0.5.division", "P0.5.mixed"),
        r"divid\w* (?:two )?fractions?|(?:compound|stacked|complex) fractions?|mixed numbers?|"
        r"improper fractions?|br[uü]che dividieren|(?:divisi[oó]n de|dividir) fracciones",
        "For (a/b)÷(c/d), multiply (a/b) by d/c where b,d,c are nonzero. In a stacked fraction, "
        "identify the whole numerator and whole denominator before taking a reciprocal. A mixed "
        "number w+a/b with nonnegative whole part and b>0 is (wb+a)/b. For a negative mixed number, "
        "apply the leading sign to the whole magnitude. Check division by multiplying the quotient by the divisor.",
    ),
    _Method(
        ("P0.5",),
        r"fractions?|common denominator|denominator|numerator|reciprocal of a fraction|"
        r"br[uü]che?|nenner|fracciones|denominador",
        "For adding or subtracting fractions, use equal-sized parts. Rewrite over a common denominator "
        "such as the least common multiple of the denominators. (a/b)±(c/d)=(ad±bc)/(bd) is another "
        "route when b,d are nonzero. For multiplication use ac/(bd). For division also require c≠0 "
        "and multiply by the divisor's reciprocal. Reduce by dividing both numerator and denominator "
        "by a common nonzero factor. The resulting fraction must keep its original value. "
        "To solve for a missing numerator or denominator in a proportion a/b = c/d, cross-multiply with b,d≠0 "
        "and verify by simplifying both sides.",
    ),
    _Method(
        ("P0.8", "P0.9"),
        r"fractional exponent\w*|negative exponent\w*|exponent laws?|powers and roots|radicals?|"
        r"square roots?|nth roots?|potenzgesetz\w*|leyes? de (?:los )?exponentes|ra[ií]ces?",
        "Use a^m·a^n=a^(m+n) for the same base where the powers are defined. Negative integer powers "
        "require a nonzero base and mean a reciprocal. For fractional powers of a nonnegative base use "
        "a^(m/n)=(ⁿ√a)^m with n positive, excluding zero for negative m. Over the reals, even roots need "
        "nonnegative radicands. √(x²)=|x|. Solving x²=A gives both signs when A>0, even though √A "
        "denotes the nonnegative principal square root. "
        "To recover an unknown exponent from a^x=B (a>0, a≠1, B>0), take logarithms x=log_a(B)=ln(B)/ln(a) "
        "and check by substituting back.",
    ),
    _Method(
        ("P0.21", "P0.14"),
        r"line(?:ar)? (?:graphs?|slope)|slope (?:between|of a line)|rise over run|(?:x|y)[ -]intercept|"
        r"point[ -]slope|geradensteigung|pendiente de (?:la |una )?recta",
        "For slope from two points use (y₂−y₁)/(x₂−x₁) with x₂≠x₁. If x₂=x₁ and the points differ, "
        "the line is vertical and has undefined slope. With a nonvertical slope m and point (x₀,y₀) "
        "use y−y₀=m(x−x₀). With a known intercept b use y=mx+b. Verify the line with a known point "
        "and keep the same subtraction order in both differences.",
    ),
    _Method(
        ("P0.3",),
        r"displacement|signed (?:change|movement)|(?:total )?distance travel(?:l)?ed|endpoint separation|number line movement",
        "Position and distance. First check whether the path or monotone motion is explicitly given. Two "
        "endpoints alone establish signed displacement (final minus initial) and endpoint separation (its "
        "magnitude). Name those results separately. With endpoints alone, state that total distance traveled "
        "is undetermined and at least the endpoint separation. Do not infer direct motion from endpoints. On a "
        "line, total distance equals endpoint separation if there were no reversals. When a full path consists "
        "of specified direct legs, add the magnitude of each leg. Keep the original measurement units.",
    ),
    _Method(
        ("P0.1", "P0.2", "P0.4", "P0.6"),
        r"arithmetic|place value|order of operations|sign rules?|absolute value|prime factor\w*|"
        r"least common multiple|greatest common (?:factor|divisor)|gcf|lcm|scientific notation|repeating decimals?|"
        r"rechenregeln|orden de operaciones|notaci[oó]n cient[ií]fica",
        "For addition and multiplication, group convenient terms or split by place value and distribute a factor. "
        "Keep subtraction in the original order or rewrite it as adding the opposite. To check a quotient q, "
        "multiply it by the nonzero divisor and recover the dividend. Follow explicit grouping before powers "
        "and use left-to-right order within equal-precedence multiplication/division or addition/subtraction. "
        "For scientific notation use a×10^k with 1≤|a|<10 for a nonzero number. Check sign and magnitude.",
    ),
)

_TOPIC_REQUEST = re.compile(
    r"\b(?:quick reference|cheat sheet|overview|formula(?:s| sheet)?|methods?|rules?|"
    r"where (?:do i|to) start|how (?:do|should) i start|what (?:do i|should i) use|"
    r"f[oó]rmulas?|m[eé]todos?|formel\w*|methode\w*)\b",
    re.I,
)
_CATALOG_ID = re.compile(r"section-(\d+)\.(\d+)")


def method_reference(course_id: str, message: str, section_id: str = "") -> str:
    """Select one lesson reference for a turn already eligible for math teaching."""
    if course_id != "math-analysis" or not message.strip():
        return ""
    wording = " ".join(message.split()).replace("‑", "-").replace("−", "-")
    section = _CATALOG_ID.fullmatch(section_id or "")
    if section:
        section_id = f"s-{section[1]}-{section[2]}"
    match = next(
        (method for method in _METHODS if re.search(rf"(?<!\w)(?:{method.signals})(?!\w)", wording, re.I)),
        None,
    )
    if match is None and _TOPIC_REQUEST.search(wording):
        scoped = [method for method in _METHODS if section_id in method.sections]
        match = next((method for method in scoped if method.sections[0] == section_id), None)
        if match is None and len(scoped) == 1:
            match = scoped[0]
    return match.reference if match else ""
