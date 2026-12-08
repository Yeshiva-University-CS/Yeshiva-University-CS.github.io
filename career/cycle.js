// Recruiting-cycle configuration shared by the profile and tracker pages.
//
// A cycle is named for the graduation year of its full-time class: cycle Y covers
// Y graduates (seeking full-time) and Y+1 graduates (seeking internships, summer Y).
//
// When a new recruiting cycle starts, bump CURRENT_CYCLE and the ?v= tag on the
// <script src="../cycle.js?v=..."> lines in profile/index.html and tracker/index.html.
(function (root) {
    'use strict';

    const CURRENT_CYCLE = 2027;
    const FIRST_CYCLE = 2026; // first cycle the tracker covered

    // All cycles from newest to oldest, e.g. [2027, 2026].
    function allCycles() {
        const years = [];
        for (let y = CURRENT_CYCLE; y >= FIRST_CYCLE; y--) years.push(y);
        return years;
    }

    root.CAREER_CYCLE = Object.freeze({ CURRENT_CYCLE, FIRST_CYCLE, allCycles });
})(typeof window !== 'undefined' ? window : globalThis);
