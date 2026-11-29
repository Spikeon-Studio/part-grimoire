//! The scrying glass: a window to find the camera of each view of a part-grimoire chapter.
//!
//! Select a view, pull the picture to turn the camera, set the explode distance, and save. The save writes
//! the camera to visions.toml in the chapter folder, the file that `part-grimoire divine` writes. The
//! pictures come from the oracle (`part-grimoire oracle`), which uses the renderer of the cast.
//!
//! Start it with `part-grimoire gaze [CHAPTER]`.

mod camera;
mod oracle;
mod tabs;
mod textfield;

use std::borrow::Cow;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Mutex;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use std::time::Duration;

use gpui::{
    canvas, div, img, prelude::*, px, rgb, size, AnyElement, App, Application, Bounds, ClickEvent, Context,
    CursorStyle, Div, ElementId, Entity, FocusHandle, ImgResourceLoader, KeyDownEvent, MouseButton, MouseDownEvent, MouseMoveEvent,
    MouseUpEvent, ObjectFit, Pixels, Point, RenderImage, Resource, ScrollDelta, ScrollWheelEvent, SharedString, Stateful, TitlebarOptions,
    Window, WindowBounds, WindowOptions,
};

use camera::Camera;
use oracle::{Aspect, Candidate, Chapter, ChapterData, Factors, IdMap, Oracle, PageData, Summons, ViewRow};
use textfield::TextField;

const UNCIAL: &[u8] = include_bytes!("../../docs/assets/fonts/UncialAntiqua-Regular.ttf");
const TITLE_FONT: &str = "Uncial Antiqua";

const PREVIEW_SIZE: u32 = 900;
const DRAG_PREVIEW_SIZE: u32 = 560;
const RENDER_DEBOUNCE_MS: u64 = 300;
const DRAG_DEBOUNCE_MS: u64 = 90;
const WHEEL_STEP_PX: f32 = 40.0;

// The colours of the glass: leather, parchment, and gold, as in the part-grimoire docs.
const LEATHER: u32 = 0x1d1510;
const PANEL: u32 = 0x2a1f18;
const PANEL_HI: u32 = 0x3a2b20;
const BORDER: u32 = 0x55402e;
const PARCHMENT: u32 = 0xd8bf99;
const PARCHMENT_EDGE: u32 = 0xa88a64;
const INK: u32 = 0xf2e4c8;
const INK_DARK: u32 = 0x2e1f13;
const MUTED: u32 = 0xb59c79;
const GOLD: u32 = 0xd8ac52;
const GREEN: u32 = 0x9fc46e;
const AMBER: u32 = 0xe8a43c;
const BLUE: u32 = 0x8fb3d9;
const RED: u32 = 0xec7a5c;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Tab {
    Visions,
    Illuminations,
    Page,
    Reagents,
}

/// How a text field converts its text for the rubric.
#[derive(Clone, Copy, PartialEq, Eq)]
enum FieldKind {
    Text,
    Number,
    Whole,
}

struct Field {
    input: Entity<TextField>,
    original: String,
    kind: FieldKind,
}

enum Phase {
    Waking,
    Ready,
    Failed(SharedString),
}

/// An action that waits until the user discards the change of the view.
#[derive(Clone)]
enum Pending {
    Select(usize),
    Tab(Tab),
    Aspect(Aspect),
    Reload,
    Quit,
}

/// A pull of the picture: it turns the camera, or it moves one item group along its line.
struct Drag {
    x: f32,
    y: f32,
    start: Camera,
    item: Option<ItemDrag>,
}

struct ItemDrag {
    name: String,
    /// The move on the screen (in window pixels) for 1 mm along the line of the item.
    vector: [f64; 2],
    start_mm: f64,
    explode: f64,
}

/// Where the picture is on the screen: the box of the image element and the size of the picture.
#[derive(Clone, Copy)]
struct Frame {
    origin: [f64; 2],
    scale: f64,
}

struct Glass {
    summons: Summons,
    oracle: Option<Arc<Oracle>>,
    phase: Phase,
    chapter: Option<Chapter>,
    selected: usize,
    camera: Camera,
    explode: Option<f64>,
    start_camera: Camera,
    start_explode: Option<f64>,
    preview: Option<(PathBuf, Arc<RenderImage>)>,
    incoming: Option<PathBuf>,
    factors: Factors,
    start_factors: Factors,
    ids: Option<Arc<IdMap>>,
    incoming_ids: Option<Arc<IdMap>>,
    picture_box: Rc<Cell<Option<Bounds<Pixels>>>>,
    hover_item: Option<String>,
    hidden: BTreeSet<String>,
    start_hidden: BTreeSet<String>,
    parts_open: bool,
    tab: Tab,
    data: Option<ChapterData>,
    page: Option<PageData>,
    fields: BTreeMap<String, Field>,
    large: Option<String>,
    casting: bool,
    cast_log: Arc<Mutex<Vec<String>>>,
    cast_all: bool,
    cast_manifest: bool,
    render_seq: Arc<AtomicU64>,
    rendering: bool,
    renderer: SharedString,
    render_error: Option<SharedString>,
    drag: Option<Drag>,
    wheel: f32,
    candidates: Vec<Candidate>,
    divining: bool,
    checked: Vec<bool>,
    busy: Option<SharedString>,
    notice: Option<SharedString>,
    warning: Option<SharedString>,
    error: Option<SharedString>,
    pending: Option<Pending>,
    focus: FocusHandle,
}

impl Glass {
    fn new(summons: Summons, cx: &mut Context<Self>) -> Self {
        let mut glass = Self {
            summons,
            oracle: None,
            phase: Phase::Waking,
            chapter: None,
            selected: 0,
            camera: [0.0, 0.0],
            explode: None,
            start_camera: [0.0, 0.0],
            start_explode: None,
            preview: None,
            incoming: None,
            factors: Factors::new(),
            start_factors: Factors::new(),
            ids: None,
            incoming_ids: None,
            picture_box: Rc::new(Cell::new(None)),
            hover_item: None,
            hidden: BTreeSet::new(),
            start_hidden: BTreeSet::new(),
            parts_open: false,
            tab: Tab::Visions,
            data: None,
            page: None,
            fields: BTreeMap::new(),
            large: None,
            casting: false,
            cast_log: Arc::new(Mutex::new(Vec::new())),
            cast_all: false,
            cast_manifest: false,
            render_seq: Arc::new(AtomicU64::new(0)),
            rendering: false,
            renderer: SharedString::default(),
            render_error: None,
            drag: None,
            wheel: 0.0,
            candidates: Vec::new(),
            divining: false,
            checked: Vec::new(),
            busy: None,
            notice: None,
            warning: None,
            error: None,
            pending: None,
            focus: cx.focus_handle(),
        };
        glass.wake(cx);
        glass
    }

    /// Start the oracle and read the chapter.
    fn wake(&mut self, cx: &mut Context<Self>) {
        let summons = self.summons.clone();
        cx.spawn(async move |this, cx| {
            let res = cx
                .background_executor()
                .spawn(async move {
                    let oracle = Oracle::summon(&summons)?;
                    let chapter = oracle.views()?;
                    Ok::<_, String>((Arc::new(oracle), chapter))
                })
                .await;
            this.update(cx, |this, cx| {
                match res {
                    Ok((oracle, chapter)) => {
                        this.oracle = Some(oracle);
                        this.phase = Phase::Ready;
                        this.apply_chapter(chapter, None, cx);
                    }
                    Err(e) => this.phase = Phase::Failed(e.into()),
                }
                cx.notify();
            })
            .ok();
        })
        .detach();
    }

    /// Send a job to the oracle on a background thread, then give the result to `done`.
    fn ask<T: Send + 'static>(
        &mut self,
        cx: &mut Context<Self>,
        job: impl FnOnce(&Oracle) -> Result<T, String> + Send + 'static,
        done: impl FnOnce(&mut Self, Result<T, String>, &mut Context<Self>) + 'static,
    ) {
        let Some(oracle) = self.oracle.clone() else { return };
        cx.spawn(async move |this, cx| {
            let res = cx.background_executor().spawn(async move { job(&oracle) }).await;
            this.update(cx, |this, cx| {
                done(this, res, cx);
                cx.notify();
            })
            .ok();
        })
        .detach();
    }

    // ------------------------------------------------------------ the chapter and the views

    fn apply_chapter(&mut self, chapter: Chapter, want: Option<String>, cx: &mut Context<Self>) {
        let index = want
            .and_then(|key| chapter.views.iter().position(|v| v.key == key))
            .unwrap_or(0);
        self.chapter = Some(chapter);
        self.select(index, cx);
        self.load_meta(cx);
    }

    fn view(&self) -> Option<&ViewRow> {
        self.chapter.as_ref()?.views.get(self.selected)
    }

    fn view_count(&self) -> usize {
        self.chapter.as_ref().map_or(0, |c| c.views.len())
    }

    fn select(&mut self, index: usize, cx: &mut Context<Self>) {
        let Some(view) = self.chapter.as_ref().and_then(|c| c.views.get(index)).cloned() else { return };
        self.selected = index;
        self.start_camera = camera::normalize(view.camera);
        self.start_explode = view.explode.map(camera::clamp_explode);
        self.camera = self.start_camera;
        self.explode = self.start_explode;
        self.start_factors = view.items.iter().map(|i| (i.name.clone(), i.factor)).collect();
        self.factors = self.start_factors.clone();
        self.start_hidden = view.parts.iter().filter(|p| p.hidden).map(|p| p.name.clone()).collect();
        self.hidden = self.start_hidden.clone();
        self.parts_open = false;
        self.ids = None;
        self.incoming_ids = None;
        self.hover_item = None;
        self.candidates.clear();
        self.divining = false;
        self.checked = vec![false; self.chapter.as_ref().map_or(0, |c| c.rules.len())];
        self.notice = None;
        self.warning = None;
        self.error = None;
        self.render_error = None;
        self.pending = None;
        self.drag = None;
        self.schedule_render(0, PREVIEW_SIZE, cx);
        cx.notify();
    }

    fn dirty(&self) -> bool {
        self.view().is_some()
            && (self.camera != self.start_camera
                || self.explode != self.start_explode
                || self.factors != self.start_factors
                || self.hidden != self.start_hidden)
    }

    fn can_turn(&self) -> bool {
        matches!(self.phase, Phase::Ready) && self.view().is_some() && self.busy.is_none() && !self.casting
    }

    // ------------------------------------------------------------ the camera

    fn set_camera(&mut self, next: Camera, cx: &mut Context<Self>) {
        if !self.can_turn() {
            return;
        }
        let next = camera::normalize(next);
        if next == self.camera {
            return;
        }
        self.camera = next;
        self.notice = None;
        self.warning = None;
        self.schedule_render(RENDER_DEBOUNCE_MS, PREVIEW_SIZE, cx);
        cx.notify();
    }

    fn turn(&mut self, d_azimuth: f64, d_elevation: f64, cx: &mut Context<Self>) {
        self.set_camera([self.camera[0] + d_azimuth, self.camera[1] + d_elevation], cx);
    }

    fn set_explode(&mut self, mm: f64, cx: &mut Context<Self>) {
        if !self.can_turn() || self.explode.is_none() {
            return;
        }
        let next = camera::clamp_explode(mm);
        if Some(next) == self.explode {
            return;
        }
        self.explode = Some(next);
        self.notice = None;
        self.warning = None;
        self.schedule_render(RENDER_DEBOUNCE_MS, PREVIEW_SIZE, cx);
        cx.notify();
    }

    fn scale_explode(&mut self, factor: f64, cx: &mut Context<Self>) {
        if let Some(mm) = self.explode {
            self.set_explode(camera::scale_explode(mm, factor), cx);
        }
    }

    fn set_factor(&mut self, name: &str, factor: f64, delay: u64, size: u32, cx: &mut Context<Self>) {
        if !self.can_turn() {
            return;
        }
        let factor = ((factor.max(0.0)) * 1000.0).round() / 1000.0;
        if self.factors.get(name) == Some(&factor) {
            return;
        }
        self.factors.insert(name.to_string(), factor);
        self.notice = None;
        self.warning = None;
        self.schedule_render(delay, size, cx);
        cx.notify();
    }

    fn reset(&mut self, cx: &mut Context<Self>) {
        if !self.dirty() {
            return;
        }
        self.camera = self.start_camera;
        self.explode = self.start_explode;
        self.factors = self.start_factors.clone();
        self.hidden = self.start_hidden.clone();
        self.notice = None;
        self.warning = None;
        self.schedule_render(0, PREVIEW_SIZE, cx);
        cx.notify();
    }

    /// Ask the oracle for a picture after `delay` ms. A newer request cancels an older one.
    fn schedule_render(&mut self, delay: u64, size: u32, cx: &mut Context<Self>) {
        let Some(oracle) = self.oracle.clone() else { return };
        let Some(view) = self.view() else { return };
        let key = view.key.clone();
        let (camera, explode) = (self.camera, self.explode);
        let factors = self.factors.clone();
        let hide: Vec<String> = self.hidden.iter().cloned().collect();
        let latest = self.render_seq.clone();
        let seq = latest.fetch_add(1, Ordering::SeqCst) + 1;
        self.rendering = true;
        cx.spawn(async move |this, cx| {
            if delay > 0 {
                cx.background_executor().timer(Duration::from_millis(delay)).await;
            }
            if latest.load(Ordering::SeqCst) != seq {
                return;
            }
            let still = latest.clone();
            let res = cx
                .background_executor()
                .spawn(async move {
                    // The oracle answers one request at a time: skip a request that is already old.
                    (still.load(Ordering::SeqCst) == seq).then(|| {
                        let rendered = oracle.render(&key, camera, explode, &factors, &hide, size)?;
                        let ids = match &rendered.ids {
                            Some(path) => Some(Arc::new(IdMap::read(path, rendered.groups.clone())?)),
                            None => None,
                        };
                        Ok::<_, String>((rendered, ids))
                    })
                })
                .await;
            let Some(res) = res else { return };
            this.update(cx, |this, cx| {
                if this.render_seq.load(Ordering::SeqCst) != seq {
                    return;
                }
                this.rendering = false;
                match res {
                    Ok((r, ids)) => {
                        this.incoming = Some(PathBuf::from(r.png));
                        this.incoming_ids = ids;
                        this.renderer = r.renderer.into();
                        this.render_error = None;
                    }
                    Err(e) => this.render_error = Some(e.into()),
                }
                cx.notify();
            })
            .ok();
        })
        .detach();
    }

    /// Show the new picture when it is loaded. The old picture stays until then, so the stage does not flash.
    fn take_incoming(&mut self, window: &mut Window, cx: &mut Context<Self>) {
        let Some(path) = self.incoming.clone() else { return };
        let resource = Resource::Path(Arc::from(path.as_path()));
        match window.use_asset::<ImgResourceLoader>(&resource, cx) {
            Some(Ok(image)) => {
                if let Some((old_path, old)) = self.preview.replace((path, image)) {
                    cx.remove_asset::<ImgResourceLoader>(&Resource::Path(Arc::from(old_path.as_path())));
                    window.drop_image(old).ok();
                }
                self.incoming = None;
                self.ids = self.incoming_ids.take();
            }
            Some(Err(e)) => {
                self.render_error = Some(format!("The glass cannot read the picture: {e}").into());
                cx.remove_asset::<ImgResourceLoader>(&resource);
                self.incoming = None;
            }
            None => {}
        }
    }

    // ------------------------------------------------------------ save, divine, and the chapter

    fn save(&mut self, cx: &mut Context<Self>) {
        if !self.can_turn() {
            return;
        }
        let Some(view) = self.view() else { return };
        let key = view.key.clone();
        let (camera, explode) = (self.camera, self.explode);
        let factors = self.factors.clone();
        let job_factors = factors.clone();
        let hidden = self.hidden.clone();
        let job_hide: Vec<String> = hidden.iter().cloned().collect();
        self.busy = Some("Saving…".into());
        self.notice = None;
        self.warning = None;
        self.error = None;
        cx.notify();
        let job_key = key.clone();
        self.ask(
            cx,
            move |o| o.save(&job_key, camera, explode, &job_factors, &job_hide),
            move |this, res, cx| {
                this.busy = None;
                match res {
                    Ok(saved) => {
                        if let Some(chapter) = this.chapter.as_mut() {
                            if let Some(row) = chapter.views.iter_mut().find(|v| v.key == key) {
                                *row = saved.view.clone();
                            }
                        }
                        if this.view().is_some_and(|v| v.key == key) {
                            this.start_camera = camera;
                            this.start_explode = explode;
                            this.start_factors = factors;
                            this.start_hidden = hidden;
                        }
                        this.load_meta(cx);
                        if saved.overridden.is_empty() {
                            this.notice = Some(
                                format!("Saved in {}. The next cast uses this camera.", file_name(&saved.visions))
                                    .into(),
                            );
                        } else {
                            this.warning = Some(
                                format!(
                                    "Saved in {}, but the rubric also sets the {} of this view, and the rubric \
                                     wins. Remove that key from the rubric to use the saved value.",
                                    file_name(&saved.visions),
                                    saved.overridden.join(" and ")
                                )
                                .into(),
                            );
                        }
                    }
                    Err(e) => this.error = Some(format!("The save failed: {e}").into()),
                }
            },
        );
    }

    fn divine(&mut self, cx: &mut Context<Self>) {
        if !self.can_turn() || self.divining {
            return;
        }
        let Some(view) = self.view() else { return };
        let key = view.key.clone();
        let (camera, explode) = (self.camera, self.explode);
        let factors = self.factors.clone();
        let hide: Vec<String> = self.hidden.iter().cloned().collect();
        self.divining = true;
        self.candidates.clear();
        cx.notify();
        self.ask(
            cx,
            move |o| o.divine(&key, camera, explode, &factors, &hide),
            move |this, res, _| {
                this.divining = false;
                match res {
                    Ok(d) => this.candidates = d.candidates,
                    Err(e) => this.error = Some(format!("The divination failed: {e}").into()),
                }
            },
        );
    }

    fn load_chapter(&mut self, aspect: Option<Aspect>, cx: &mut Context<Self>) {
        let want = self.view().map(|v| v.key.clone());
        self.busy = Some(if aspect.is_some() { "Casting the aspect…" } else { "Reading the incantation again…" }.into());
        self.error = None;
        cx.notify();
        self.ask(
            cx,
            move |o| match &aspect {
                Some(a) => o.aspect(a),
                None => o.reload(),
            },
            move |this, res, cx| {
                this.busy = None;
                match res {
                    Ok(chapter) => this.apply_chapter(chapter, want, cx),
                    Err(e) => this.error = Some(e.into()),
                }
            },
        );
    }

    // ------------------------------------------------------------ leave a view

    /// Do the action now, or after "Discard the change" if the view has a change that is not saved.
    fn guard(&mut self, action: Pending, cx: &mut Context<Self>) {
        if self.dirty() && self.busy.is_none() {
            self.pending = Some(action);
            cx.notify();
        } else {
            self.run(action, cx);
        }
    }

    fn run(&mut self, action: Pending, cx: &mut Context<Self>) {
        self.pending = None;
        match action {
            Pending::Select(index) => self.select(index, cx),
            Pending::Tab(tab) => {
                self.reset(cx);
                self.tab = tab;
                cx.notify();
            }
            Pending::Aspect(aspect) => self.load_chapter(Some(aspect), cx),
            Pending::Reload => self.load_chapter(None, cx),
            Pending::Quit => cx.quit(),
        }
    }

    fn step(&mut self, delta: isize, cx: &mut Context<Self>) {
        let next = self.selected as isize + delta;
        if next >= 0 && (next as usize) < self.view_count() {
            self.guard(Pending::Select(next as usize), cx);
        }
    }

    // ------------------------------------------------------------ the mouse and the keys

    /// Where the shown picture is on the screen, from the box of the image element (object-fit: contain).
    fn frame(&self) -> Option<Frame> {
        let bounds = self.picture_box.get()?;
        let ids = self.ids.as_ref()?;
        let (bx, by) = (f32::from(bounds.origin.x) as f64, f32::from(bounds.origin.y) as f64);
        let (bw, bh) = (f32::from(bounds.size.width) as f64, f32::from(bounds.size.height) as f64);
        let (iw, ih) = (ids.width as f64, ids.height as f64);
        if iw <= 0.0 || ih <= 0.0 {
            return None;
        }
        let scale = (bw / iw).min(bh / ih);
        Some(Frame { origin: [bx + (bw - iw * scale) / 2.0, by + (bh - ih * scale) / 2.0], scale })
    }

    /// The item group under a point of the window, with its line on the screen (window pixels for 1 mm).
    fn item_at(&self, position: Point<Pixels>) -> Option<(String, [f64; 2], bool)> {
        let frame = self.frame()?;
        let x = (f32::from(position.x) as f64 - frame.origin[0]) / frame.scale;
        let y = (f32::from(position.y) as f64 - frame.origin[1]) / frame.scale;
        let group = self.ids.as_ref()?.group_at(x, y)?;
        let vector = [group.vector[0] * frame.scale, group.vector[1] * frame.scale];
        let moves = group.moves && self.explode.is_some_and(|e| e > 0.0);
        Some((group.name.clone(), vector, moves))
    }

    fn on_stage_down(&mut self, ev: &MouseDownEvent, window: &mut Window, cx: &mut Context<Self>) {
        window.focus(&self.focus);
        if !self.can_turn() {
            return;
        }
        let item = self.item_at(ev.position).filter(|(_, _, moves)| *moves).and_then(|(name, vector, _)| {
            let explode = self.explode?;
            let free = self.view().is_some_and(|v| v.free);
            let factor = self.factors.get(&name).copied().unwrap_or(if free { 0.0 } else { 1.0 });
            Some(ItemDrag { name, vector, start_mm: factor * explode, explode })
        });
        self.drag = Some(Drag {
            x: f32::from(ev.position.x),
            y: f32::from(ev.position.y),
            start: self.camera,
            item,
        });
        cx.notify();
    }

    fn on_drag_move(&mut self, ev: &MouseMoveEvent, _: &mut Window, cx: &mut Context<Self>) {
        let Some(drag) = &self.drag else {
            let hover = self.item_at(ev.position).map(|(name, _, _)| name);
            if hover != self.hover_item {
                self.hover_item = hover;
                cx.notify();
            }
            return;
        };
        if ev.pressed_button != Some(MouseButton::Left) {
            self.end_drag(cx);
            return;
        }
        let dx = (f32::from(ev.position.x) - drag.x) as f64;
        let dy = (f32::from(ev.position.y) - drag.y) as f64;
        if let Some(item) = &drag.item {
            // Only the part of the pull along the line of the item counts.
            let [vx, vy] = item.vector;
            let length2 = vx * vx + vy * vy;
            if length2 < 1e-6 {
                return;
            }
            let mm = (item.start_mm + (dx * vx + dy * vy) / length2).max(0.0);
            let (name, factor) = (item.name.clone(), mm / item.explode);
            self.set_factor(&name, factor, DRAG_DEBOUNCE_MS, DRAG_PREVIEW_SIZE, cx);
            return;
        }
        let next = camera::drag(drag.start, dx, dy);
        if next != self.camera {
            self.camera = next;
            self.notice = None;
            self.warning = None;
            self.schedule_render(DRAG_DEBOUNCE_MS, DRAG_PREVIEW_SIZE, cx);
            cx.notify();
        }
    }

    /// A right-click on an item hides all the items with its name. The Parts window shows them again.
    fn on_stage_right(&mut self, ev: &MouseDownEvent, window: &mut Window, cx: &mut Context<Self>) {
        window.focus(&self.focus);
        if !self.can_turn() {
            return;
        }
        if let Some((name, _, _)) = self.item_at(ev.position) {
            self.set_hidden(&name, true, cx);
            self.notice = Some(format!("{name} is hidden. Click Parts to show it again.").into());
        }
    }

    fn set_hidden(&mut self, name: &str, hide: bool, cx: &mut Context<Self>) {
        let changed = if hide { self.hidden.insert(name.to_string()) } else { self.hidden.remove(name) };
        if changed {
            self.hover_item = None;
            self.notice = None;
            self.warning = None;
            self.schedule_render(0, PREVIEW_SIZE, cx);
            cx.notify();
        }
    }

    fn add_step(&mut self, cx: &mut Context<Self>) {
        let after = self.view().and_then(|v| v.key.strip_prefix("rite:").map(str::to_string));
        self.busy = Some("Adding a step…".into());
        cx.notify();
        self.ask(
            cx,
            move |o| o.add_rite(after.as_deref()),
            |this, res, cx| {
                this.busy = None;
                match res {
                    Ok(added) => {
                        this.apply_chapter(added.chapter, Some(added.key), cx);
                        this.notice = Some(
                            "The new step shows all the parts in their assembled positions. Right-click a part to \
                             hide it. Pull a part to move it along its line."
                                .into(),
                        );
                    }
                    Err(e) => this.error = Some(e.into()),
                }
            },
        );
    }

    fn remove_step(&mut self, cx: &mut Context<Self>) {
        let Some(key) = self.view().filter(|v| v.free).map(|v| v.key.clone()) else { return };
        self.busy = Some("Removing the step…".into());
        cx.notify();
        self.ask(
            cx,
            move |o| o.remove_rite(&key),
            |this, res, cx| {
                this.busy = None;
                match res {
                    Ok(chapter) => this.apply_chapter(chapter, None, cx),
                    Err(e) => this.error = Some(e.into()),
                }
            },
        );
    }

    fn on_drag_up(&mut self, _: &MouseUpEvent, _: &mut Window, cx: &mut Context<Self>) {
        self.end_drag(cx);
    }

    fn end_drag(&mut self, cx: &mut Context<Self>) {
        if self.drag.take().is_some() {
            self.schedule_render(0, PREVIEW_SIZE, cx);
            cx.notify();
        }
    }

    fn on_wheel(&mut self, ev: &ScrollWheelEvent, _: &mut Window, cx: &mut Context<Self>) {
        if self.explode.is_none() {
            return;
        }
        match ev.delta {
            // A mouse wheel: one notch is one step, also if the system reports more than one line.
            ScrollDelta::Lines(lines) => {
                if lines.y != 0.0 {
                    self.scale_explode(if lines.y > 0.0 { 1.1 } else { 0.9 }, cx);
                }
            }
            // A touchpad: add the small moves until they make one step.
            ScrollDelta::Pixels(pixels) => {
                self.wheel += f32::from(pixels.y);
                while self.wheel.abs() >= WHEEL_STEP_PX {
                    let up = self.wheel > 0.0;
                    self.wheel -= WHEEL_STEP_PX.copysign(self.wheel);
                    self.scale_explode(if up { 1.1 } else { 0.9 }, cx);
                }
            }
        }
    }

    fn on_key(&mut self, ev: &KeyDownEvent, window: &mut Window, cx: &mut Context<Self>) {
        let key = ev.keystroke.key.as_str();
        let mods = &ev.keystroke.modifiers;
        if !self.focus.is_focused(window) {
            // A text field has the keys. Escape leaves the field.
            if key == "escape" {
                window.focus(&self.focus);
                cx.notify();
            }
            return;
        }
        if key == "escape" && (self.parts_open || self.large.is_some()) {
            self.parts_open = false;
            self.large = None;
            cx.notify();
            return;
        }
        if self.tab != Tab::Visions {
            if mods.control && key == "q" {
                self.guard(Pending::Quit, cx);
            }
            return;
        }
        if key == "escape" {
            if self.pending.is_some() {
                self.pending = None;
                cx.notify();
            } else {
                self.guard(Pending::Quit, cx);
            }
            return;
        }
        if mods.control && key == "s" {
            self.save(cx);
            return;
        }
        if mods.control && key == "q" {
            self.guard(Pending::Quit, cx);
            return;
        }
        if self.pending.is_some() || self.drag.is_some() {
            return;
        }
        let step = if mods.shift { camera::FINE_STEP_DEGREES } else { camera::KEY_STEP_DEGREES };
        // The arrow keys pull the picture, as a drag does.
        match key {
            "left" => self.turn(step, 0.0, cx),
            "right" => self.turn(-step, 0.0, cx),
            "up" => self.turn(0.0, -step, cx),
            "down" => self.turn(0.0, step, cx),
            "pageup" => self.step(-1, cx),
            "pagedown" => self.step(1, cx),
            "=" | "+" => self.scale_explode(1.1, cx),
            "-" => self.scale_explode(0.9, cx),
            "r" if !mods.control => self.reset(cx),
            "d" if !mods.control => self.divine(cx),
            _ => {}
        }
    }

    // ------------------------------------------------------------ the parts of the window

    fn button(
        &self,
        id: impl Into<ElementId>,
        label: impl Into<SharedString>,
        enabled: bool,
        cx: &mut Context<Self>,
        action: impl Fn(&mut Self, &mut Context<Self>) + 'static,
    ) -> Stateful<Div> {
        let base = div()
            .id(id)
            .px_2()
            .py_1()
            .rounded_md()
            .border_1()
            .border_color(rgb(BORDER))
            .bg(rgb(PANEL_HI))
            .text_sm()
            .flex()
            .justify_center()
            .child(label.into());
        if enabled {
            base.cursor_pointer()
                .hover(|s| s.border_color(rgb(GOLD)))
                .on_click(cx.listener(move |this, _: &ClickEvent, _, cx| action(this, cx)))
        } else {
            base.opacity(0.4)
        }
    }

    fn header(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let chapter = self.chapter.as_ref();
        let ready = matches!(self.phase, Phase::Ready) && self.busy.is_none();
        let mut aspects: Vec<AnyElement> = Vec::new();
        if let Some(ch) = chapter.filter(|c| c.aspects.len() > 1) {
            for (i, aspect) in ch.aspects.iter().enumerate() {
                let active = *aspect == ch.aspect;
                let text = aspect.iter().map(|(k, v)| format!("{k} {v}")).collect::<Vec<_>>().join(", ");
                let target = aspect.clone();
                let chip = self
                    .button(("aspect", i), text, ready && !active, cx, move |this, cx| {
                        this.guard(Pending::Aspect(target.clone()), cx)
                    })
                    .when(active, |d| d.border_color(rgb(GOLD)).text_color(rgb(GOLD)).opacity(1.0));
                aspects.push(chip.into_any_element());
            }
        }
        div()
            .flex()
            .items_center()
            .gap_3()
            .px_4()
            .py_2()
            .bg(rgb(PANEL))
            .border_b_1()
            .border_color(rgb(BORDER))
            .child(div().font_family(TITLE_FONT).text_xl().text_color(rgb(GOLD)).child("The Scrying Glass"))
            .child(
                div()
                    .text_sm()
                    .text_color(rgb(MUTED))
                    .child(chapter.map_or_else(|| self.summons.chapter.clone(), |c| format!("{} v{}", c.title, c.version))),
            )
            .children(aspects)
            .child(div().flex_1())
            .when_some(self.busy.clone(), |d, busy| d.child(div().text_sm().text_color(rgb(GOLD)).child(busy)))
            .child(self.button("reload", "Read the incantation again", ready, cx, |this, cx| {
                this.guard(Pending::Reload, cx)
            }))
            .child(self.cast_controls(ready, cx))
            .child(self.button("close", "Close", true, cx, |this, cx| this.guard(Pending::Quit, cx)))
    }

    fn view_list(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let mut rows: Vec<AnyElement> = Vec::new();
        if let Some(ch) = &self.chapter {
            for (i, view) in ch.views.iter().enumerate() {
                let active = i == self.selected;
                let thumb = div()
                    .flex_none()
                    .size(px(48.))
                    .rounded_sm()
                    .overflow_hidden()
                    .bg(rgb(PARCHMENT))
                    .border_1()
                    .border_color(rgb(PARCHMENT_EDGE))
                    .when_some(view.picture.clone(), |d, pic| {
                        d.child(img(PathBuf::from(pic)).size_full().min_w_0().min_h_0().object_fit(ObjectFit::Contain))
                    });
                let row = div()
                    .id(("view", i))
                    .flex()
                    .gap_2()
                    .p_1p5()
                    .rounded_md()
                    .border_1()
                    .border_color(rgb(if active { GOLD } else { PANEL }))
                    .when(active, |d| d.bg(rgb(PANEL_HI)))
                    .cursor_pointer()
                    .hover(|s| s.bg(rgb(PANEL_HI)))
                    .on_click(cx.listener(move |this, _: &ClickEvent, _, cx| {
                        if i != this.selected {
                            this.guard(Pending::Select(i), cx);
                        }
                    }))
                    .child(thumb)
                    .child(
                        div()
                            .flex()
                            .flex_col()
                            .gap_1()
                            .min_w_0()
                            .child(div().text_sm().child(view.label.clone()))
                            .child(div().flex().flex_wrap().gap_1().children(badges(view))),
                    );
                rows.push(row.into_any_element());
            }
        }
        div()
            .id("views")
            .w(px(270.))
            .flex_none()
            .flex()
            .flex_col()
            .gap_1()
            .p_2()
            .overflow_y_scroll()
            .border_r_1()
            .border_color(rgb(BORDER))
            .bg(rgb(PANEL))
            .children(rows)
            .child(
                div().pt_2().child(
                    self.button(
                        "add-step",
                        "+ Add a step",
                        matches!(self.phase, Phase::Ready) && self.busy.is_none() && !self.casting,
                        cx,
                        |t, cx| t.guard_then(cx, Self::add_step),
                    ),
                ),
            )
    }

    /// Do the action only if the view has no change that is not saved.
    fn guard_then(&mut self, cx: &mut Context<Self>, action: fn(&mut Self, &mut Context<Self>)) {
        if self.dirty() {
            self.warning = Some("Save or reset the change of this view first.".into());
            cx.notify();
        } else {
            action(self, cx);
        }
    }

    fn stage(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let view = self.view();
        let label: SharedString = view.map_or_else(SharedString::default, |v| v.label.clone().into());
        let text: SharedString = view.map_or_else(SharedString::default, |v| v.text.clone().into());
        let index = self.selected;
        let count = self.view_count();
        let picture: AnyElement = match (&self.preview, &self.phase) {
            (Some((_, image)), _) => img(image.clone())
                .size_full()
                .min_w_0()
                .min_h_0()
                .object_fit(ObjectFit::Contain)
                .into_any_element(),
            (None, Phase::Failed(e)) => stage_text(format!("The oracle did not wake: {e}")).into_any_element(),
            (None, Phase::Waking) => stage_text(
                "The oracle wakes. It reads the chapter and casts the incantation. This can take a minute.",
            )
            .into_any_element(),
            (None, Phase::Ready) => stage_text(if self.render_error.is_some() {
                "No picture."
            } else {
                "The oracle renders the view…"
            })
            .into_any_element(),
        };
        let readout = self.drag.as_ref().map(|drag| {
            let text = match (&drag.item, self.explode) {
                (Some(item), Some(e)) => {
                    let factor = self.factors.get(&item.name).copied().unwrap_or(0.0);
                    format!("{}: {} along its line (factor {factor:.2})", item.name, camera::millimetres(factor * e))
                }
                _ => format!(
                    "Azimuth {} · Elevation {}",
                    camera::degrees(self.camera[0]),
                    camera::degrees(self.camera[1])
                ),
            };
            div()
                .absolute()
                .top_2()
                .left_2()
                .px_2()
                .py_1()
                .rounded_md()
                .bg(rgb(PANEL))
                .text_sm()
                .text_color(rgb(GOLD))
                .child(text)
        });
        let spinner = (self.rendering && self.preview.is_some()).then(|| {
            div()
                .absolute()
                .bottom_2()
                .right_2()
                .px_2()
                .py_1()
                .rounded_md()
                .bg(rgb(PANEL))
                .text_xs()
                .text_color(rgb(GOLD))
                .child("The oracle renders…")
        });
        let hint = if view.is_some_and(|v| !v.items.is_empty()) {
            "Pull an item to move it along its line. Right-click an item to hide it. Pull the background to turn \
             the camera. The mouse wheel changes the explode distance."
        } else if self.explode.is_some() {
            "Pull the picture to turn the camera. The mouse wheel changes the explode distance."
        } else {
            "Pull the picture to turn the camera."
        };
        div()
            .flex_1()
            .min_w_0()
            .flex()
            .flex_col()
            .gap_2()
            .p_3()
            .child(
                div()
                    .flex()
                    .items_center()
                    .gap_3()
                    .child(self.button("prev", "‹", index > 0, cx, |this, cx| this.step(-1, cx)))
                    .child(
                        div()
                            .flex_1()
                            .min_w_0()
                            .flex()
                            .flex_col()
                            .child(div().font_family(TITLE_FONT).text_lg().text_color(rgb(GOLD)).child(label))
                            .child(div().text_sm().text_color(rgb(MUTED)).child(text)),
                    )
                    .child(self.button("next", "›", index + 1 < count, cx, |this, cx| this.step(1, cx))),
            )
            .child(
                div()
                    .id("stage")
                    .relative()
                    .flex_1()
                    .min_h_0()
                    .flex()
                    .items_center()
                    .justify_center()
                    .rounded_lg()
                    .border_2()
                    .border_color(rgb(if self.drag.is_some() { GOLD } else { PARCHMENT_EDGE }))
                    .bg(rgb(PARCHMENT))
                    .overflow_hidden()
                    .when(self.can_turn(), |d| d.cursor_grab())
                    .when(self.hover_item.is_some(), |d| d.cursor(CursorStyle::PointingHand))
                    .when(self.drag.is_some(), |d| d.cursor_grabbing())
                    .on_mouse_down(MouseButton::Left, cx.listener(Self::on_stage_down))
                    .on_mouse_down(MouseButton::Right, cx.listener(Self::on_stage_right))
                    .on_scroll_wheel(cx.listener(Self::on_wheel))
                    .child(
                        div().absolute().top_0().left_0().size_full().p_3().flex().child(
                            div().relative().size_full().min_w_0().min_h_0().flex().child(picture).child({
                                let cell = self.picture_box.clone();
                                canvas(move |bounds, _, _| cell.set(Some(bounds)), |_, _, _, _| {})
                                    .absolute()
                                    .top_0()
                                    .left_0()
                                    .size_full()
                            }),
                        ),
                    )
                    .children(readout)
                    .children(spinner)
                    .when(view.is_some_and(|v| !v.parts.is_empty()), |d| {
                        let label = if self.hidden.is_empty() {
                            "Parts".to_string()
                        } else {
                            format!("Parts ({} hidden)", self.hidden.len())
                        };
                        d.child(
                            div().absolute().top_2().right_2().child(
                                self.button("parts", label, self.can_turn(), cx, |t, cx| {
                                    t.parts_open = true;
                                    cx.notify();
                                })
                                .bg(rgb(PANEL)),
                            ),
                        )
                    }),
            )
            .when_some(self.render_error.clone(), |d, e| d.child(div().text_sm().text_color(rgb(RED)).child(e)))
            .child(
                div()
                    .flex()
                    .text_xs()
                    .text_color(rgb(MUTED))
                    .child(div().flex_1().child(hint))
                    .when(!self.renderer.is_empty(), |d| d.child(format!("renderer: {}", self.renderer))),
            )
    }

    fn controls(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let turn = self.can_turn();
        let dirty = self.dirty();
        let view = self.view();
        let mut panel = div()
            .id("controls")
            .w(px(320.))
            .flex_none()
            .flex()
            .flex_col()
            .gap_3()
            .p_3()
            .overflow_y_scroll()
            .border_l_1()
            .border_color(rgb(BORDER))
            .bg(rgb(PANEL));
        if view.is_none() {
            return panel;
        }

        let az = self.camera[0];
        let el = self.camera[1];
        panel = panel
            .child(section("Camera"))
            .child(value_row("Azimuth", camera::degrees(az)))
            .child(
                div()
                    .flex()
                    .gap_1()
                    .child(self.button("az-15", "−15°", turn, cx, |t, cx| t.turn(-15.0, 0.0, cx)).flex_1())
                    .child(self.button("az-1", "−1°", turn, cx, |t, cx| t.turn(-1.0, 0.0, cx)).flex_1())
                    .child(self.button("az+1", "+1°", turn, cx, |t, cx| t.turn(1.0, 0.0, cx)).flex_1())
                    .child(self.button("az+15", "+15°", turn, cx, |t, cx| t.turn(15.0, 0.0, cx)).flex_1()),
            )
            .child(value_row("Elevation", camera::degrees(el)))
            .child(
                div()
                    .flex()
                    .gap_1()
                    .child(self.button("el-5", "−5°", turn, cx, |t, cx| t.turn(0.0, -5.0, cx)).flex_1())
                    .child(self.button("el-1", "−1°", turn, cx, |t, cx| t.turn(0.0, -1.0, cx)).flex_1())
                    .child(self.button("el+1", "+1°", turn, cx, |t, cx| t.turn(0.0, 1.0, cx)).flex_1())
                    .child(self.button("el+5", "+5°", turn, cx, |t, cx| t.turn(0.0, 5.0, cx)).flex_1()),
            )
            .child(
                div()
                    .flex()
                    .gap_1()
                    .child(self.button("front", "Front", turn, cx, |t, cx| t.set_camera([0.0, 0.0], cx)).flex_1())
                    .child(self.button("right", "Right", turn, cx, |t, cx| t.set_camera([90.0, 0.0], cx)).flex_1())
                    .child(self.button("top", "Top", turn, cx, |t, cx| t.set_camera([0.0, 89.0], cx)).flex_1())
                    .child(self.button("iso", "Iso", turn, cx, |t, cx| t.set_camera([-45.0, 35.0], cx)).flex_1()),
            );

        if let Some(mm) = self.explode {
            panel = panel.child(value_row("Explode", camera::millimetres(mm))).child(
                div()
                    .flex()
                    .gap_1()
                    .child(self.button("ex-10", "−10%", turn, cx, |t, cx| t.scale_explode(0.9, cx)).flex_1())
                    .child(self.button("ex-05", "−0.5", turn, cx, move |t, cx| t.set_explode(mm - 0.5, cx)).flex_1())
                    .child(self.button("ex+05", "+0.5", turn, cx, move |t, cx| t.set_explode(mm + 0.5, cx)).flex_1())
                    .child(self.button("ex+10", "+10%", turn, cx, |t, cx| t.scale_explode(1.1, cx)).flex_1()),
            );
        }

        let items = view.map(|v| v.items.clone()).unwrap_or_default();
        if !items.is_empty() {
            panel = panel.child(section("Items"));
            let e = self.explode.unwrap_or(0.0);
            let free = view.is_some_and(|v| v.free);
            for (i, item) in items.into_iter().enumerate() {
                let factor = self.factors.get(&item.name).copied().unwrap_or(item.factor);
                let changed = (factor - item.default).abs() > 1e-9;
                let (n1, n2, n3) = (item.name.clone(), item.name.clone(), item.name.clone());
                let active = self.hover_item.as_deref() == Some(item.name.as_str())
                    || self.drag.as_ref().and_then(|d| d.item.as_ref()).is_some_and(|d| d.name == item.name);
                panel = panel
                    .child(
                        div()
                            .flex()
                            .text_sm()
                            .child(
                                div()
                                    .flex_1()
                                    .min_w_0()
                                    .text_color(rgb(if active {
                                        GOLD
                                    } else if item.from == "rubric" {
                                        AMBER
                                    } else {
                                        MUTED
                                    }))
                                    .child(if item.from == "rubric" {
                                        format!("{} (the rubric decides)", item.name)
                                    } else {
                                        item.name.clone()
                                    }),
                            )
                            .child(div().child(format!("{} (×{factor:.2})", camera::millimetres(factor * e)))),
                    )
                    .child(
                        div()
                            .flex()
                            .gap_1()
                            .child(
                                self.button(("item-", i), "−0.25×", turn, cx, move |t, cx| {
                                    t.set_factor(&n1, factor - 0.25, RENDER_DEBOUNCE_MS, PREVIEW_SIZE, cx)
                                })
                                .flex_1(),
                            )
                            .child(
                                self.button(("item+", i), "+0.25×", turn, cx, move |t, cx| {
                                    t.set_factor(&n2, factor + 0.25, RENDER_DEBOUNCE_MS, PREVIEW_SIZE, cx)
                                })
                                .flex_1(),
                            )
                            .child(
                                self.button(("item0", i), if free { "Assembled" } else { "Incantation" }, turn && changed, cx, move |t, cx| {
                                    t.set_factor(&n3, item.default, RENDER_DEBOUNCE_MS, PREVIEW_SIZE, cx)
                                })
                                .flex_1(),
                            ),
                    );
            }
        }

        panel = panel.child(
            div()
                .flex()
                .items_center()
                .gap_2()
                .child(self.button("reset", "Reset", dirty && turn, cx, |t, cx| t.reset(cx)))
                .child(div().flex_1())
                .when(dirty, |d| d.child(div().text_xs().text_color(rgb(AMBER)).child("Not saved")))
                .child(
                    self.button("save", "Save", turn, cx, |t, cx| t.save(cx))
                        .when(turn, |b| b.bg(rgb(GOLD)).text_color(rgb(INK_DARK)).border_color(rgb(GOLD))),
                ),
        );

        if self.pending.is_some() {
            panel = panel.child(
                div()
                    .flex()
                    .flex_col()
                    .gap_2()
                    .p_2()
                    .rounded_md()
                    .border_1()
                    .border_color(rgb(AMBER))
                    .child(div().text_sm().child("The change of this view is not saved."))
                    .child(
                        div()
                            .flex()
                            .gap_2()
                            .child(self.button("keep", "Keep editing", true, cx, |t, cx| {
                                t.pending = None;
                                cx.notify();
                            }))
                            .child(
                                self.button("discard", "Discard the change", true, cx, |t, cx| {
                                    if let Some(action) = t.pending.take() {
                                        t.run(action, cx);
                                    }
                                })
                                .text_color(rgb(RED)),
                            ),
                    ),
            );
        }

        for (text, colour) in [(&self.error, RED), (&self.warning, AMBER), (&self.notice, GREEN)] {
            if let Some(text) = text {
                panel = panel.child(div().text_sm().text_color(rgb(colour)).child(text.clone()));
            }
        }

        if view.is_some_and(|v| v.free) {
            panel = panel.child(
                self.button("remove-step", "Remove this step", turn, cx, |t, cx| t.remove_step(cx)).text_color(rgb(RED)),
            );
        }

        panel = panel.child(section("Divination")).child(
            self.button(
                "divine",
                if self.divining { "The oracle divines…" } else { "Divine the best cameras" },
                turn && !self.divining,
                cx,
                |t, cx| t.divine(cx),
            ),
        );
        for (i, c) in self.candidates.iter().enumerate() {
            let target = c.camera;
            let active = camera::normalize(target) == self.camera;
            panel = panel.child(
                self.button(
                    ("candidate", i),
                    format!(
                        "{}, {}  ·  {:.0}% seen  ·  {:.0}% filled",
                        camera::degrees(target[0]),
                        camera::degrees(target[1]),
                        c.min_visible * 100.0,
                        c.fill * 100.0
                    ),
                    turn,
                    cx,
                    move |t, cx| t.set_camera(target, cx),
                )
                .justify_start()
                .when(active, |b| b.border_color(rgb(GOLD)).text_color(rgb(GOLD))),
            );
        }

        let rules = self.chapter.as_ref().map(|c| c.rules.clone()).unwrap_or_default();
        if view.is_some_and(|v| v.explode.is_some()) && !rules.is_empty() {
            panel = panel.child(section("Check the picture"));
            for (i, rule) in rules.into_iter().enumerate() {
                let on = self.checked.get(i).copied().unwrap_or(false);
                panel = panel.child(
                    div()
                        .id(("rule", i))
                        .flex()
                        .gap_2()
                        .text_sm()
                        .cursor_pointer()
                        .on_click(cx.listener(move |t, _: &ClickEvent, _, cx| {
                            if let Some(c) = t.checked.get_mut(i) {
                                *c = !*c;
                                cx.notify();
                            }
                        }))
                        .child(div().flex_none().text_color(rgb(if on { GREEN } else { MUTED })).child(if on {
                            "☑"
                        } else {
                            "☐"
                        }))
                        .child(
                            div()
                                .flex_1()
                                .min_w_0()
                                .text_color(rgb(if on { INK } else { MUTED }))
                                .child(format!("{}. {rule}", i + 1)),
                        ),
                );
            }
        }

        panel = panel.child(section("The picture of the last cast"));
        panel = match view.and_then(|v| v.picture.clone()) {
            Some(pic) => panel.child(
                div()
                    .h(px(200.))
                    .flex()
                    .overflow_hidden()
                    .rounded_md()
                    .bg(rgb(PARCHMENT))
                    .p_2()
                    .child(img(PathBuf::from(pic)).size_full().min_w_0().min_h_0().object_fit(ObjectFit::Contain)),
            ),
            None => panel.child(div().text_sm().text_color(rgb(MUTED)).child("The pages folder has no picture of this view.")),
        };

        panel.child(section("Keys")).child(
            div().text_xs().text_color(rgb(MUTED)).flex().flex_col().gap_0p5().children([
                "Pull an item: move it along its line. Right-click: hide it.",
                "Arrow keys: turn 5°. With Shift: turn 1°.",
                "+ and −: change the explode distance 10%.",
                "Page Up and Page Down: the previous or next view.",
                "Ctrl+S: save. R: reset. D: divine. Esc: close.",
            ]),
        )
    }
}

impl Render for Glass {
    fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        self.take_incoming(window, cx);
        div()
            .id("glass")
            .track_focus(&self.focus)
            .on_key_down(cx.listener(Self::on_key))
            .on_mouse_move(cx.listener(Self::on_drag_move))
            .on_mouse_up(MouseButton::Left, cx.listener(Self::on_drag_up))
            .size_full()
            .flex()
            .flex_col()
            .bg(rgb(LEATHER))
            .text_color(rgb(INK))
            .child(self.header(cx))
            .child(self.tab_bar(cx))
            .child(match self.tab {
                Tab::Visions => div()
                    .flex_1()
                    .min_h_0()
                    .flex()
                    .child(self.view_list(cx))
                    .child(self.stage(cx))
                    .child(self.controls(cx))
                    .into_any_element(),
                Tab::Illuminations => self.illuminations(cx).into_any_element(),
                Tab::Page => self.page_tab(cx).into_any_element(),
                Tab::Reagents => self.reagents_tab(cx).into_any_element(),
            })
            .children(self.parts_modal(cx))
            .children(self.large_modal(cx))
            .children(self.cast_panel(cx))
    }
}

fn badges(view: &ViewRow) -> Vec<AnyElement> {
    let mut out: Vec<(&str, u32)> = Vec::new();
    match view.camera_from.as_str() {
        "visions" => out.push(("Saved", GREEN)),
        "incantation" => out.push(("Camera in incantation", BLUE)),
        "scrying" => out.push(("Default camera", MUTED)),
        _ => {}
    }
    if view.camera_from == "rubric" || view.explode_from.as_deref() == Some("rubric") {
        out.push(("Rubric decides", AMBER));
    }
    out.into_iter()
        .map(|(label, colour)| {
            div()
                .px_1()
                .rounded_sm()
                .border_1()
                .border_color(rgb(colour))
                .text_color(rgb(colour))
                .text_xs()
                .child(label)
                .into_any_element()
        })
        .collect()
}

fn section(title: &'static str) -> impl IntoElement {
    div()
        .mt_1()
        .pb_1()
        .border_b_1()
        .border_color(rgb(BORDER))
        .font_family(TITLE_FONT)
        .text_color(rgb(GOLD))
        .child(title)
}

fn value_row(label: &'static str, value: String) -> impl IntoElement {
    div()
        .flex()
        .text_sm()
        .child(div().flex_1().text_color(rgb(MUTED)).child(label))
        .child(div().text_color(rgb(INK)).child(value))
}

fn stage_text(text: impl Into<SharedString>) -> impl IntoElement {
    div()
        .size_full()
        .flex()
        .items_center()
        .justify_center()
        .p_8()
        .text_color(rgb(INK_DARK))
        .child(text.into())
}

fn file_name(path: &str) -> String {
    Path::new(path).file_name().map_or_else(|| path.to_string(), |n| n.to_string_lossy().into_owned())
}

const HELP: &str = "\
scrying-glass: find the camera of each view of a part-grimoire chapter.

Usage: scrying-glass [CHAPTER] [--aspect AXIS=VALUE]... [--renderer auto|gl|soft]

CHAPTER is the chapter folder, or its rubric.toml (default: the current folder).
Start the glass with `part-grimoire gaze`. It then uses the Python of part-grimoire.
If you start it directly, it uses `part-grimoire` from the PATH, or $PART_GRIMOIRE_PYTHON.";

fn parse_args() -> Result<Summons, i32> {
    let mut summons = Summons { chapter: ".".into(), aspect: Vec::new(), renderer: None };
    let mut chapter_set = false;
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "-h" | "--help" => {
                println!("{HELP}");
                return Err(0);
            }
            "-V" | "--version" => {
                println!("scrying-glass {}", env!("CARGO_PKG_VERSION"));
                return Err(0);
            }
            "--aspect" | "--renderer" => {
                let Some(value) = args.next() else {
                    eprintln!("scrying-glass: {arg} needs a value");
                    return Err(2);
                };
                if arg == "--aspect" {
                    if !value.contains('=') {
                        eprintln!("scrying-glass: --aspect {value}: use AXIS=VALUE");
                        return Err(2);
                    }
                    summons.aspect.push(value);
                } else {
                    summons.renderer = Some(value);
                }
            }
            _ if arg.starts_with('-') => {
                eprintln!("scrying-glass: unknown option {arg}\n\n{HELP}");
                return Err(2);
            }
            _ if !chapter_set => {
                summons.chapter = arg;
                chapter_set = true;
            }
            _ => {
                eprintln!("scrying-glass: give one chapter only");
                return Err(2);
            }
        }
    }
    Ok(summons)
}

fn main() {
    let summons = match parse_args() {
        Ok(s) => s,
        Err(code) => std::process::exit(code),
    };
    let name = Path::new(&summons.chapter)
        .canonicalize()
        .ok()
        .and_then(|p| p.file_name().map(|n| n.to_string_lossy().into_owned()))
        .unwrap_or_else(|| summons.chapter.clone());
    Application::new().run(move |cx: &mut App| {
        cx.text_system().add_fonts(vec![Cow::Borrowed(UNCIAL)]).ok();
        textfield::bind_keys(cx);
        let bounds = Bounds::centered(None, size(px(1440.), px(920.)), cx);
        let options = WindowOptions {
            window_bounds: Some(WindowBounds::Windowed(bounds)),
            titlebar: Some(TitlebarOptions {
                title: Some(format!("The Scrying Glass: {name}").into()),
                ..Default::default()
            }),
            app_id: Some("scrying-glass".into()),
            window_min_size: Some(size(px(980.), px(620.))),
            ..Default::default()
        };
        let summons = summons.clone();
        cx.open_window(options, move |window, cx| {
            let glass = cx.new(|cx| Glass::new(summons, cx));
            window.focus(&glass.read(cx).focus);
            glass
        })
        .expect("The glass cannot open a window.");
        cx.on_window_closed(|cx| cx.quit()).detach();
        cx.activate(true);
    });
}
