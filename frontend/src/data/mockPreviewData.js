/**
 * FILE: src/data/mockPreviewData.js
 *
 * PURPOSE:
 *   Example price plans for the public Pricing page. This is page text, not
 *   platform data: there is no payment system. All other preview data was
 *   removed when the real APIs replaced it (last in Phase 7).
 */

export const PREVIEW_PRICING_TIERS = [
  {
    name: "Student Starter",
    price: "$0",
    period: "/month",
    description: "Core foundational lessons, introductory quizzes, and community leaderboards.",
    features: [
      "Public learning path previews",
      "Core security & networking modules",
      "Progress tracking & badges",
      "Guided introductory labs",
    ],
    highlighted: false,
  },
  {
    name: "Pro Learner",
    price: "$14",
    period: "/month",
    description: "Full access to isolated virtual labs, CTF challenges, and defensive tracks.",
    features: [
      "Unlimited isolated lab resets",
      "Browser-based Linux terminal access",
      "Full CTF challenge library",
      "Verified completion certificates",
    ],
    highlighted: true,
  },
  {
    name: "Academic & Teams",
    price: "Custom",
    period: "per cohort",
    description: "Instructor authoring tools, cohort analytics, and admin governance workflows.",
    features: [
      "Instructor course & lab builder",
      "Cohort progress & quiz analytics",
      "Role-based access & approval flows",
      "Dedicated lab resource quotas",
    ],
    highlighted: false,
  },
];
