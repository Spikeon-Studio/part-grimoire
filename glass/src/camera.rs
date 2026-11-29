//! The rules of the camera: the same limits as the view editor of the ExoWorks model manager.

pub const ELEVATION_LIMIT: f64 = 89.0;
pub const EXPLODE_MIN_MM: f64 = 0.0;
pub const EXPLODE_MAX_MM: f64 = 2000.0;
pub const EXPLODE_STEP_MM: f64 = 0.5;
pub const DRAG_DEGREES_PER_PIXEL: f64 = 0.5;
pub const KEY_STEP_DEGREES: f64 = 5.0;
pub const FINE_STEP_DEGREES: f64 = 1.0;

pub type Camera = [f64; 2];

fn round2(value: f64) -> f64 {
    (value * 100.0).round() / 100.0 + 0.0
}

/// The azimuth in the range (-180, 180].
pub fn wrap_azimuth(degrees: f64) -> f64 {
    if !degrees.is_finite() {
        return 0.0;
    }
    let wrapped = round2((degrees + 180.0).rem_euclid(360.0) - 180.0);
    if wrapped <= -180.0 {
        180.0
    } else {
        wrapped
    }
}

pub fn clamp_elevation(degrees: f64) -> f64 {
    if !degrees.is_finite() {
        return 0.0;
    }
    round2(degrees.clamp(-ELEVATION_LIMIT, ELEVATION_LIMIT))
}

pub fn clamp_explode(mm: f64) -> f64 {
    if !mm.is_finite() {
        return EXPLODE_MIN_MM;
    }
    round2(mm.clamp(EXPLODE_MIN_MM, EXPLODE_MAX_MM))
}

pub fn normalize(camera: Camera) -> Camera {
    [wrap_azimuth(camera[0]), clamp_elevation(camera[1])]
}

/// A pull of the picture to the right turns the part to the right (the azimuth goes down). A pull down
/// lifts the camera.
pub fn drag(start: Camera, dx: f64, dy: f64) -> Camera {
    normalize([
        start[0] - dx * DRAG_DEGREES_PER_PIXEL,
        start[1] + dy * DRAG_DEGREES_PER_PIXEL,
    ])
}

/// The explode distance times the factor, on the 0.5 mm grid. It always changes by one step or more.
pub fn scale_explode(mm: f64, factor: f64) -> f64 {
    let mut next = (mm * factor / EXPLODE_STEP_MM).round() * EXPLODE_STEP_MM;
    if factor > 1.0 && next <= mm {
        next = mm + EXPLODE_STEP_MM;
    }
    if factor < 1.0 && next >= mm {
        next = mm - EXPLODE_STEP_MM;
    }
    clamp_explode(next)
}

pub fn degrees(value: f64) -> String {
    format!("{value:.1}°")
}

pub fn millimetres(value: f64) -> String {
    format!("{value:.1} mm")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn azimuth_wraps() {
        assert_eq!(wrap_azimuth(190.0), -170.0);
        assert_eq!(wrap_azimuth(-180.0), 180.0);
        assert_eq!(wrap_azimuth(540.0), 180.0);
        assert_eq!(wrap_azimuth(-45.5), -45.5);
        assert_eq!(wrap_azimuth(f64::NAN), 0.0);
    }

    #[test]
    fn elevation_clamps() {
        assert_eq!(clamp_elevation(95.0), 89.0);
        assert_eq!(clamp_elevation(-120.0), -89.0);
        assert_eq!(clamp_elevation(12.345), 12.35);
    }

    #[test]
    fn drag_turns_the_camera() {
        assert_eq!(drag([0.0, 30.0], 20.0, 0.0), [-10.0, 30.0]);
        assert_eq!(drag([0.0, 30.0], 0.0, 200.0), [0.0, 89.0]);
        assert_eq!(drag([175.0, 0.0], -20.0, 0.0), [-175.0, 0.0]);
    }

    #[test]
    fn explode_scales_on_the_grid() {
        assert_eq!(scale_explode(10.0, 1.1), 11.0);
        assert_eq!(scale_explode(10.0, 0.9), 9.0);
        assert_eq!(scale_explode(1.0, 1.1), 1.5);
        assert_eq!(scale_explode(0.0, 0.9), 0.0);
        assert_eq!(scale_explode(2000.0, 1.1), 2000.0);
    }
}
