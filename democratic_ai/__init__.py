"""
democratic_ai : Bibliothèque haute performance pour la théorie des esquisses d'Ehresmann,
la saturation de graphes compositifs, la modélisation dans Set et les bases de données catégoriques.
"""

from .core import (
    Object,
    Arrow,
    identity,
    default_composition,
    CompositiveGraph,
    GraphBuilder,
    Category,
    Functor,
    Cone,
    Cocone,
    Sketch,
    SetModel,
)
from .lazy import (
    LazySetModel,
    SetModelMorphism,
)
from .library import (
    StandardSketches,
    find_isomorphism,
    export_model_dashboard,
    export_isomorphism_comparison,
)
from .free import FreeModelBuilder
from .io import (
    sketch_to_dict,
    sketch_from_dict,
    save_sketch_json,
    load_sketch_json,
    save_model_json,
    load_model_json,
    save_functor_json,
    load_functor_json,
)
from .cql import (
    RelationalSchema,
    migrate_pullback,
    migrate_sigma,
    migrate_pi,
    export_migration_report,
)
from .guardrail import (
    CategoricalGuardrail,
    ValidationReport,
)

__all__ = [
    "Object",
    "Arrow",
    "identity",
    "default_composition",
    "CompositiveGraph",
    "GraphBuilder",
    "Category",
    "Functor",
    "Cone",
    "Cocone",
    "Sketch",
    "SetModel",
    "LazySetModel",
    "SetModelMorphism",
    "StandardSketches",
    "find_isomorphism",
    "export_model_dashboard",
    "export_isomorphism_comparison",
    "sketch_to_dict",
    "sketch_from_dict",
    "save_sketch_json",
    "load_sketch_json",
    "save_model_json",
    "load_model_json",
    "save_functor_json",
    "load_functor_json",
    "FreeModelBuilder",
    "RelationalSchema",
    "migrate_pullback",
    "migrate_sigma",
    "migrate_pi",
    "export_migration_report",
    "CategoricalGuardrail",
    "ValidationReport",
]

from .families import ProjectiveFamily, InductiveFamily, ExtendedSketch
from .logic import Formula, EqPath, UniqueKey, SurjectiveCover, And, ForAll, syntaxize_theory, semantize_sketch
from .tensor import tensor_square, tensor_full, tensor_cartesian, tensor_square_functors, tensor_full_functors, functor_graph
from .trames import Trame, TrameMorphism, ProlongementSpec, TrameSystem, LogicTrames
from .patchworks import Patchwork, PatchworkFigure, PatchworkTriangle, PatchworkCone, PatchworkMorphism, transform_triangle, transform_figure

from .llm_agent import (
    CertifiedKnowledgeExtractor,
    make_browser_cli_backend,
    make_llamacpp_backend,
    make_openai_compat_backend,
)

from .prototypes import Propagator, NaturalMetamorphosis, generate_prototype
from .enriched import JTensorSystem, JEnrichedSystem
from .trames import TrameSemantics
from .patchworks import TransformationStandard, ComparisonProtocol
from .logic import classify_theory, semantize_cocones

from .apps import AuditResult, auditer_factures, fusionner_listes_csv, verifier_planning

from .ai_discovery import (
    DiscoveredPatternReport,
    TrameOpenWorldReasoner,
    align_agents_via_patchwork,
    discover_sketch_from_data,
)

from .code_architect import ArchitectureReport, audit_python_package, build_code_architecture_schema

from .mes import (
    ConceptColimit,
    MemoryEvolutiveSystem,
    Pattern,
    TransitionFunctor,
)

from .agent_orchestrator import (
    ClarificationStep,
    InteractiveConeClarifier,
    MicroStepResult,
    PatchworkWebSynthesizer,
    SketchGuidedCoder,
    SynthesisReport,
)

from .agent_orchestrator import FeatureDelivery, FeatureOrchestrator
