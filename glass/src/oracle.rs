//! The oracle: the Python render server (`part-grimoire oracle`). The glass sends one JSON request on
//! each line of its standard input and reads one JSON answer on each line of its standard output.

use std::collections::BTreeMap;
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::Mutex;

use serde::de::DeserializeOwned;
use serde::Deserialize;
use serde_json::{json, Value};

use crate::camera::Camera;

pub type Aspect = BTreeMap<String, String>;

#[derive(Clone, Debug, Deserialize)]
pub struct ViewRow {
    pub key: String,
    pub label: String,
    pub text: String,
    pub camera: Camera,
    pub camera_from: String,
    pub explode: Option<f64>,
    pub explode_from: Option<String>,
    pub picture: Option<String>,
    #[serde(default)]
    pub items: Vec<ItemRow>,
    #[serde(default)]
    pub parts: Vec<PartRow>,
    #[serde(default)]
    pub free: bool,
}

/// An item name that a rite view can show, and if the view hides it.
#[derive(Clone, Debug, Deserialize)]
pub struct PartRow {
    pub name: String,
    pub hidden: bool,
}

#[derive(Clone, Debug, Deserialize)]
pub struct RiteWords {
    pub key: String,
    pub title: String,
    pub text: String,
    pub incantation_title: String,
    pub incantation_text: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct ReagentLine {
    pub name: String,
    pub kind: String,
    pub qty: u32,
    pub used_in: Vec<String>,
    pub unit_price: Option<f64>,
    pub cost: Option<f64>,
    pub packs: u32,
    pub grams: Option<f64>,
    pub price: Option<f64>,
    pub pack: Option<u32>,
    pub url: String,
    pub notes: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Materia {
    pub name: String,
    pub density: f64,
    pub price_per_kg: f64,
}

/// The words of the chapter, the materia, and the reagent list (the BOM).
#[derive(Clone, Debug, Deserialize)]
pub struct ChapterData {
    pub file: String,
    pub chapter: BTreeMap<String, String>,
    pub materia: Materia,
    pub rites: Vec<RiteWords>,
    pub reagents: Vec<ReagentLine>,
    pub total: f64,
    pub grams: f64,
    pub unpriced: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Picture {
    pub key: String,
    pub label: String,
    pub path: String,
}

/// The page text as the next cast writes it, and the pictures of the last cast.
#[derive(Clone, Debug, Deserialize)]
pub struct PageData {
    pub folder: String,
    pub text: String,
    pub pictures: Vec<Picture>,
    pub cast: bool,
    pub current: bool,
    pub warnings: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Added {
    pub key: String,
    #[serde(flatten)]
    pub chapter: Chapter,
}

/// The items that a rite moves, by name, with their explode factor.
#[derive(Clone, Debug, Deserialize)]
pub struct ItemRow {
    pub name: String,
    pub factor: f64,
    pub default: f64,
    pub from: String,
}

/// The factor of each item name of a rite.
pub type Factors = BTreeMap<String, f64>;

#[derive(Clone, Debug, Deserialize)]
pub struct Chapter {
    pub title: String,
    pub version: String,
    pub aspect: Aspect,
    pub aspects: Vec<Aspect>,
    pub rules: Vec<String>,
    pub views: Vec<ViewRow>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Rendered {
    pub png: String,
    pub renderer: String,
    pub ids: Option<String>,
    #[serde(default)]
    pub groups: Vec<Group>,
}

/// An item group of a rite picture: its name and the move on the picture (in pixels) for 1 mm along its line.
#[derive(Clone, Debug, Deserialize)]
pub struct Group {
    pub name: String,
    pub vector: [f64; 2],
    #[serde(default)]
    pub moves: bool,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Saved {
    pub visions: String,
    pub view: ViewRow,
    pub overridden: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Candidate {
    pub camera: Camera,
    pub min_visible: f64,
    pub fill: f64,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Divined {
    pub candidates: Vec<Candidate>,
}

/// How to start the oracle: the chapter folder and the options of the command line.
#[derive(Clone, Debug)]
pub struct Summons {
    pub chapter: String,
    pub aspect: Vec<String>,
    pub renderer: Option<String>,
}

struct Pipes {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
    next_id: u64,
}

pub struct Oracle {
    pipes: Mutex<Pipes>,
}

impl Oracle {
    /// Start the oracle and wait until it has read the chapter. `$PART_GRIMOIRE_PYTHON` (set by
    /// `part-grimoire gaze`) selects the Python; else the glass uses `part-grimoire` from the PATH.
    pub fn summon(summons: &Summons) -> Result<Self, String> {
        let mut command = match std::env::var("PART_GRIMOIRE_PYTHON") {
            Ok(python) if !python.is_empty() => {
                let mut c = Command::new(python);
                c.args(["-m", "partgrimoire"]);
                c
            }
            _ => Command::new("part-grimoire"),
        };
        command.arg("oracle").arg(&summons.chapter);
        for item in &summons.aspect {
            command.args(["--aspect", item]);
        }
        if let Some(renderer) = &summons.renderer {
            command.args(["--renderer", renderer]);
        }
        let mut child = command
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|e| format!("Cannot start the oracle (part-grimoire oracle): {e}"))?;
        let stdin = child.stdin.take().ok_or("The oracle has no standard input.")?;
        let stdout = BufReader::new(child.stdout.take().ok_or("The oracle has no standard output.")?);
        let mut pipes = Pipes { child, stdin, stdout, next_id: 1 };
        match read_line(&mut pipes.stdout)? {
            Line::Answer(_) => Ok(Self { pipes: Mutex::new(pipes) }),
            Line::Event(_) => Err("The oracle gave a progress line before it was ready.".into()),
        }
    }

    fn call<T: DeserializeOwned>(&self, request: Value) -> Result<T, String> {
        self.call_with(request, &mut |_| {})
    }

    /// Send a request. `event` gets each progress line that comes before the answer.
    fn call_with<T: DeserializeOwned>(&self, mut request: Value, event: &mut dyn FnMut(String)) -> Result<T, String> {
        let mut pipes = self.pipes.lock().map_err(|_| "The oracle lock is broken.".to_string())?;
        let id = pipes.next_id;
        pipes.next_id += 1;
        request["id"] = json!(id);
        let line = format!("{request}\n");
        pipes
            .stdin
            .write_all(line.as_bytes())
            .and_then(|_| pipes.stdin.flush())
            .map_err(|e| format!("The oracle stopped: {e}"))?;
        let data = loop {
            match read_line(&mut pipes.stdout)? {
                Line::Event(text) => event(text),
                Line::Answer(data) => break data,
            }
        };
        serde_json::from_value(data).map_err(|e| format!("The oracle gave an answer that the glass cannot read: {e}"))
    }

    pub fn views(&self) -> Result<Chapter, String> {
        self.call(json!({"op": "views"}))
    }

    pub fn render(
        &self,
        key: &str,
        camera: Camera,
        explode: Option<f64>,
        items: &Factors,
        hide: &[String],
        size: u32,
    ) -> Result<Rendered, String> {
        self.call(json!({"op": "render", "key": key, "camera": camera, "explode": explode, "items": items,
                         "hide": hide, "size": size}))
    }

    pub fn save(
        &self,
        key: &str,
        camera: Camera,
        explode: Option<f64>,
        items: &Factors,
        hide: &[String],
    ) -> Result<Saved, String> {
        self.call(json!({"op": "save", "key": key, "camera": camera, "explode": explode, "items": items,
                         "hide": hide}))
    }

    pub fn chapter(&self) -> Result<ChapterData, String> {
        self.call(json!({"op": "chapter"}))
    }

    pub fn edit(&self, changes: Vec<Value>) -> Result<ChapterData, String> {
        self.call(json!({"op": "edit", "changes": changes}))
    }

    pub fn page(&self) -> Result<PageData, String> {
        self.call(json!({"op": "page"}))
    }

    pub fn cast(&self, all: bool, manifest: bool, event: &mut dyn FnMut(String)) -> Result<Chapter, String> {
        self.call_with(json!({"op": "cast", "all": all, "manifest": manifest}), event)
    }

    pub fn add_rite(&self, after: Option<&str>) -> Result<Added, String> {
        self.call(json!({"op": "add_rite", "after": after}))
    }

    pub fn remove_rite(&self, key: &str) -> Result<Chapter, String> {
        self.call(json!({"op": "remove_rite", "key": key}))
    }

    pub fn divine(
        &self,
        key: &str,
        camera: Camera,
        explode: Option<f64>,
        items: &Factors,
        hide: &[String],
    ) -> Result<Divined, String> {
        self.call(json!({"op": "divine", "key": key, "camera": camera, "explode": explode, "items": items,
                         "hide": hide}))
    }

    pub fn aspect(&self, aspect: &Aspect) -> Result<Chapter, String> {
        self.call(json!({"op": "aspect", "aspect": aspect}))
    }

    pub fn reload(&self) -> Result<Chapter, String> {
        self.call(json!({"op": "reload"}))
    }
}

impl Drop for Oracle {
    fn drop(&mut self) {
        if let Ok(pipes) = self.pipes.get_mut() {
            let _ = pipes.child.kill();
            let _ = pipes.child.wait();
        }
    }
}

enum Line {
    Event(String),
    Answer(Value),
}

fn read_line(stdout: &mut BufReader<ChildStdout>) -> Result<Line, String> {
    let mut line = String::new();
    loop {
        line.clear();
        let n = stdout.read_line(&mut line).map_err(|e| format!("The oracle stopped: {e}"))?;
        if n == 0 {
            return Err("The oracle stopped. Read its error in the terminal.".into());
        }
        if !line.trim().is_empty() {
            break;
        }
    }
    let answer: Value =
        serde_json::from_str(&line).map_err(|e| format!("The oracle wrote a line that is not JSON: {e}"))?;
    if answer["event"].is_string() {
        return Ok(Line::Event(answer["text"].as_str().unwrap_or_default().to_string()));
    }
    if answer["ok"].as_bool() == Some(true) {
        Ok(Line::Answer(answer["data"].clone()))
    } else {
        Err(answer["error"].as_str().unwrap_or("The oracle gave an error with no text.").to_string())
    }
}

/// The object-ID map of a rite picture: one byte for each pixel, 1 + the group index of the item, or 0.
pub struct IdMap {
    pub width: u32,
    pub height: u32,
    pub data: Vec<u8>,
    pub groups: Vec<Group>,
}

impl IdMap {
    pub fn read(path: &str, groups: Vec<Group>) -> Result<Self, String> {
        let file = std::fs::File::open(path).map_err(|e| format!("Cannot open the ID map {path}: {e}"))?;
        let mut reader = png::Decoder::new(file).read_info().map_err(|e| format!("Cannot read the ID map: {e}"))?;
        let mut data = vec![0; reader.output_buffer_size()];
        let info = reader.next_frame(&mut data).map_err(|e| format!("Cannot read the ID map: {e}"))?;
        if info.color_type != png::ColorType::Grayscale || info.bit_depth != png::BitDepth::Eight {
            return Err("The ID map is not an 8-bit grey PNG.".into());
        }
        data.truncate(info.buffer_size());
        Ok(Self { width: info.width, height: info.height, data, groups })
    }

    /// The group under a pixel of the picture, if a moved item is there.
    pub fn group_at(&self, x: f64, y: f64) -> Option<&Group> {
        if x < 0.0 || y < 0.0 || x >= self.width as f64 || y >= self.height as f64 {
            return None;
        }
        let value = self.data[y as usize * self.width as usize + x as usize];
        if value == 0 {
            None
        } else {
            self.groups.get(value as usize - 1)
        }
    }
}
