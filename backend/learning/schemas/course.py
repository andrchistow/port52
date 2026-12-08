from pydantic import BaseModel, Field


class TrackOut(BaseModel):
    slug: str
    title: str
    short_description: str
    icon: str | None = None
    courses_count: int = 0


class CourseCard(BaseModel):
    slug: str
    title: str
    short_description: str
    track: dict
    level: str
    estimated_minutes: int
    modules_count: int
    lessons_count: int
    checkpoints_count: int
    projects_count: int
    skills: list[str] = Field(default_factory=list)
    enrollment: dict | None = None
    cover_url: str | None = None


class LessonOut(BaseModel):
    key: str
    title: str
    objective: str
    summary: str
    kind: str
    estimated_minutes: int
    xp_reward: int
    sort_order: int
    is_required: bool


class ModuleOut(BaseModel):
    key: str
    title: str
    summary: str
    objectives: list[str]
    estimated_minutes: int
    sort_order: int
    lessons: list[LessonOut]


class CourseDetail(BaseModel):
    slug: str
    title: str
    short_description: str
    description: str
    level: str
    estimated_minutes: int
    prerequisites: list[str]
    outcomes: list[str]
    skills: list[dict]
    modules: list[ModuleOut]
    enrollment: dict | None = None


class MapNode(BaseModel):
    key: str
    type: str
    title: str
    state: str
    href: str
    score: float | None = None
    is_required: bool = True
    index: int


class MapModule(BaseModel):
    key: str
    title: str
    progress: float
    collapsed_by_default: bool
    nodes: list[MapNode]


class CourseMap(BaseModel):
    course: dict
    modules: list[MapModule]
    current: dict | None
    next_review_count: int = 0
    is_enrolled: bool = False


class EnrollOut(BaseModel):
    course_slug: str
    status: str
    course_version: int
    enrolled_at: str
    first_lesson: dict
    progress: dict


class ProgressOut(BaseModel):
    course_slug: str
    completed: int
    total: int
    percent: float
    modules: list[dict]
