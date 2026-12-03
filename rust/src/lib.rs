//! The race, in Rust: the same hot loop as `python/poam/race.py::profit_curve_loop`.
//! See SPEC.md section 5. Integers only: cents and nanoseconds as i64.

/// One jump: what winning it pays, and the two deadlines we must beat.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Opportunity {
    pub edge_cents: i64,
    pub rival_ns: i64,
    pub stale_ns: i64,
}

pub const RECORD_BYTES: usize = 24;

/// Decode 24-byte little-endian records (i64 edge_cents, i64 rival_ns, i64 stale_ns).
pub fn decode(body: &[u8]) -> Result<Vec<Opportunity>, String> {
    if !body.len().is_multiple_of(RECORD_BYTES) {
        return Err(format!("file length {} is not a multiple of {RECORD_BYTES}", body.len()));
    }
    let field = |rec: &[u8], i: usize| i64::from_le_bytes(rec[i * 8..i * 8 + 8].try_into().unwrap());
    Ok(body
        .chunks_exact(RECORD_BYTES)
        .map(|r| Opportunity { edge_cents: field(r, 0), rival_ns: field(r, 1), stale_ns: field(r, 2) })
        .collect())
}

/// For each of our delays, add up the edge of every race we win.
/// We win when the trade is worth taking, we beat the rival (ties go to the rival)
/// and we arrive before the slow venue fixes its quote.
pub fn profit_curve(opps: &[Opportunity], delays_ns: &[i64]) -> Vec<i64> {
    delays_ns
        .iter()
        .map(|&delay| {
            opps.iter().fold(0i64, |total, o| {
                if o.edge_cents > 0 && delay < o.rival_ns && delay < o.stale_ns {
                    total.checked_add(o.edge_cents).expect("profit overflowed i64")
                } else {
                    total
                }
            })
        })
        .collect()
}

/// Same answer as `profit_curve`, with a smarter algorithm (mirrors
/// `profit_curve_numpy` in Python). A race is won exactly when
/// `delay < min(rival_ns, stale_ns)`, so sort the worthwhile races by that deadline
/// once, keep running totals from the latest deadline down, and answer each delay
/// with one binary search.
pub fn profit_curve_sorted(opps: &[Opportunity], delays_ns: &[i64]) -> Vec<i64> {
    let mut races: Vec<(i64, i64)> = opps
        .iter()
        .filter(|o| o.edge_cents > 0)
        .map(|o| (o.rival_ns.min(o.stale_ns), o.edge_cents))
        .collect();
    races.sort_unstable();
    // suffix[i] = total edge of races i.. ; suffix[len] = 0
    let mut suffix = vec![0i64; races.len() + 1];
    for i in (0..races.len()).rev() {
        suffix[i] = suffix[i + 1].checked_add(races[i].1).expect("profit overflowed i64");
    }
    delays_ns
        .iter()
        .map(|&delay| suffix[races.partition_point(|&(deadline, _)| deadline <= delay)])
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn opp(edge_cents: i64, rival_ns: i64, stale_ns: i64) -> Opportunity {
        Opportunity { edge_cents, rival_ns, stale_ns }
    }

    #[test]
    fn tie_goes_to_the_rival() {
        assert_eq!(profit_curve(&[opp(100, 500, 1_000)], &[499, 500]), vec![100, 0]);
        assert_eq!(profit_curve_sorted(&[opp(100, 500, 1_000)], &[499, 500]), vec![100, 0]);
    }

    #[test]
    fn sorted_matches_loop_on_scrambled_inputs() {
        let opps: Vec<_> = (0..500).map(|i| opp((i * 37) % 500 - 100, (i * 7919) % 3_000 + 1, (i * 104_729) % 5_000 + 1)).collect();
        let delays: Vec<i64> = (0..80).map(|d| (d * 7_331) % 6_000).collect();
        assert_eq!(profit_curve(&opps, &delays), profit_curve_sorted(&opps, &delays));
        assert_eq!(profit_curve_sorted(&[], &[0, 5]), vec![0, 0]);
    }

    #[test]
    fn stale_quote_must_still_be_there() {
        assert_eq!(profit_curve(&[opp(100, 1_000, 300)], &[299, 300]), vec![100, 0]);
    }

    #[test]
    fn unprofitable_jumps_are_skipped() {
        assert_eq!(profit_curve(&[opp(0, 10, 10), opp(-30, 10, 10), opp(70, 10, 10)], &[0]), vec![70]);
    }

    #[test]
    fn slower_never_earns_more() {
        let opps: Vec<_> = (0..200).map(|i| opp((i * 37) % 500 - 100, (i * 7919) % 3_000, (i * 104_729) % 5_000)).collect();
        let delays: Vec<i64> = (0..60).map(|d| d * 100).collect();
        let curve = profit_curve(&opps, &delays);
        assert!(curve.windows(2).all(|w| w[0] >= w[1]));
    }

    #[test]
    fn decode_round_trip() {
        let mut body = Vec::new();
        for v in [5i64, -7, 9] {
            body.extend_from_slice(&v.to_le_bytes());
        }
        assert_eq!(decode(&body).unwrap(), vec![opp(5, -7, 9)]);
        assert!(decode(&body[..23]).is_err());
    }
}
