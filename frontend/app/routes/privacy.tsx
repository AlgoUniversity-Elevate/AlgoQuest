// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Link } from "react-router";
import { BrandLogo } from "~/components/ui/BrandLogo";
import { Button } from "~/components/ui/Button";
import { openCookiePreferences, useOptionalConsent } from "~/lib/consent";

export function meta() {
  return [
    { title: "Privacy Policy - AlgoUniversity" },
    { name: "description", content: "AlgoUniversity Privacy Policy" },
  ];
}

export default function PrivacyPolicy() {
  const consent = useOptionalConsent();

  const handleOpenPreferences = () => {
    if (consent) {
      consent.openPreferences();
    } else {
      openCookiePreferences();
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-gray-300">
      {/* Header */}
      <div className="bg-gradient-to-b from-black to-[#0a0a0a] border-b border-gray-800">
        <div className="max-w-4xl mx-auto px-6 py-8">
          <Link to="/" className="inline-block mb-8">
            <BrandLogo size="auth" surface="dark" />
          </Link>
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-4">Privacy Policy</h1>
          <p className="text-gray-400">Effective Date: January 1, 2025</p>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-4xl mx-auto px-6 py-12">
        <div className="prose prose-invert max-w-none">
          <section className="mb-10">
            <p className="text-gray-300 leading-relaxed mb-6">
              AlgoUniversity ("us", "we", or "AlgoUniversity") is the author and publisher of the website,
              www.algouniversity.com, mobile-optimized versions of the website, digital applications, and any other
              media formats for the purposes of use and promotion of www.algouniversity.com (collectively referred to
              as the "Platform" or "Website") and other products, software and services offered on the Website by
              AlgoUniversity. We value your privacy. In this Privacy Policy ("Policy"), we describe the information
              that we collect about you when you visit our Website and use the services available on the Website
              ("Services"), and how we use and disclose that information.
            </p>
            <p className="text-gray-300 leading-relaxed">
              You understand that by using the site or site services after the effective date, you agree to be bound
              by the privacy policy. You hereby consent to the collection, utilization, sharing and disclosure of your
              information as described in this privacy policy. If you do not accept the privacy policy in its entirety,
              you must not access or use the site or the site services after the effective date.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">DATA PROTECTION PRINCIPLES</h2>
            <p className="text-gray-300 leading-relaxed mb-6">
              AlgoUniversity has adopted the following principles to govern its collection, use, retention, transfer,
              disclosure and destruction of personal data:
            </p>

            <div className="space-y-6">
              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Lawfulness, Fairness and Transparency</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be processed lawfully, fairly and in a transparent manner in relation to the data
                  subject. This means that AlgoUniversity must tell the data subject what processing will occur
                  (transparency), the processing must match the description given to the data subject (fairness), and
                  it must be for one of the purposes specified in the applicable data protection regulation (lawfulness).
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Purpose Limitation</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be collected for specified, explicit and legitimate purposes and not further
                  processed in a manner that is incompatible with those purposes. This means AlgoUniversity must
                  specify exactly what the personal data collected will be used for and limit the processing of that
                  personal data to only what is necessary to meet the specified purpose.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Data Minimisation</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be adequate, relevant and limited to what is necessary in relation to the
                  purposes for which they are processed. This means AlgoUniversity must not store any personal data
                  beyond what is strictly required.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Accuracy</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be accurate and kept up to date. This means AlgoUniversity must have processes
                  in place for identifying and addressing out-of-date, incorrect and redundant personal data.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Storage Limitation</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be kept in a form that permits identification of data subjects for no longer than
                  is necessary for the purposes for which the personal data is processed. This means AlgoUniversity
                  must, wherever possible, store personal data in a way that limits or prevents identification of the
                  data subject.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Integrity & Confidentiality</h3>
                <p className="text-gray-300 leading-relaxed">
                  Personal data shall be processed in a manner that ensures appropriate security of the personal data,
                  including protection against unauthorized or unlawful processing, and against accidental loss,
                  destruction or damage. AlgoUniversity must use appropriate technical and organizational measures to
                  ensure the integrity and confidentiality of personal data is maintained at all times.
                </p>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-primary mb-2">Accountability</h3>
                <p className="text-gray-300 leading-relaxed">
                  The Data Controller shall be responsible for, and be able to demonstrate compliance. This means
                  AlgoUniversity must demonstrate that the six data protection principles (outlined above) are met for
                  all personal data for which it is responsible.
                </p>
              </div>
            </div>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">COLLECTION OF YOUR PERSONAL INFORMATION</h2>
            <p className="text-gray-300 leading-relaxed mb-4">
              We collect personal information from individuals who want to register on our website. This information
              is not accessible to visitors using AlgoUniversity's website, either directly or by submitting a request.
              Individuals are required to create an account to be able to access certain portions of our Website.
              When they create and use an account with AlgoUniversity, they will be required to disclose and provide
              information including personal contact details like name and email address. In some cases, additional
              details like billing information including name, GST, address, PAN etc. may be required.
            </p>
            <p className="text-gray-300 leading-relaxed mb-4">
              We also automatically collect certain computer, device and browsing information when you access the
              website or use AlgoUniversity Services. This information may include:
            </p>
            <ul className="list-disc list-inside text-gray-300 space-y-2 mb-4">
              <li>Computer or mobile device information, including IP address, operating system, network system</li>
              <li>Browser type and settings</li>
              <li>Website usage information</li>
            </ul>
            <p className="text-gray-300 leading-relaxed mb-4">
              The AlgoUniversity website uses cookies and browser storage. Strictly necessary storage is used to keep
              authentication sessions, device security, theme preferences, and your consent choice working reliably.
            </p>
            <div className="rounded-xl border border-gray-800 bg-white/5 p-5 mt-4">
              <h3 className="text-lg font-semibold text-white mb-2">
                Analytics &amp; Session Replay Consent
              </h3>
              <p className="text-sm text-gray-300 leading-relaxed mb-4">
                Optional product analytics and masked session replay (powered by PostHog) are disabled by default and
                only initialized after you grant explicit consent. Form inputs and personal information (such as your
                name, email address, and phone number) are masked in session replays. You can update or revoke your
                consent preferences at any time.
              </p>
              <div className="flex flex-wrap items-center gap-3">
                <Button
                  type="button"
                  size="sm"
                  variant="primary"
                  onClick={handleOpenPreferences}
                >
                  Manage Cookie Preferences
                </Button>
                {consent?.hasDecided && (consent.preferences.analytics || consent.preferences.sessionReplay) && (
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={consent.revokeConsent}
                  >
                    Revoke Optional Consent
                  </Button>
                )}
              </div>
            </div>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">HOW WE USE THE INFORMATION WE COLLECT</h2>
            <p className="text-gray-300 leading-relaxed mb-4">
              We collect your personal information to better understand your needs and to provide you with better
              services. Specifically, we may use your personal information for:
            </p>
            <ul className="list-disc list-inside text-gray-300 space-y-2">
              <li>To provide our Services to you, including registering you for our Services</li>
              <li>For customer support and to respond to your inquiries</li>
              <li>For internal record-keeping purposes</li>
              <li>To process billing and payment</li>
              <li>To improve and maintain our Website and Services</li>
              <li>To send promotional emails about new products and special offers</li>
              <li>For market research purposes</li>
            </ul>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">DATA RETENTION</h2>
            <p className="text-gray-300 leading-relaxed mb-4">
              Personal data will be retained by AlgoUniversity until a customer has an active account on the website
              and undertakes transactions therefrom.
            </p>
            <p className="text-gray-300 leading-relaxed">
              We will retain records of all such information for five years after the account has been closed. All
              personal data should be deleted or destroyed as soon as possible where it has been confirmed that there
              is no longer a need to retain it.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">DATA PROTECTION</h2>
            <p className="text-gray-300 leading-relaxed">
              We employ procedural and technological security measures, which are reasonably designed to help protect
              your personal information from unauthorized access or disclosure. AlgoUniversity may use encryption,
              passwords, and physical security measures to help protect your personal information against unauthorized
              access and disclosure. No security measures, however, are 100% complete.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">DATA PROTECTION RIGHTS</h2>
            <p className="text-gray-300 leading-relaxed mb-4">
              We would like you to be completely aware of your data protection rights. Every customer is entitled to:
            </p>
            <ul className="list-disc list-inside text-gray-300 space-y-2 mb-4">
              <li>Information access</li>
              <li>Objection to processing</li>
              <li>Objection to automated decision-making and profiling</li>
              <li>Restriction of processing</li>
              <li>Data portability</li>
              <li>Data rectification</li>
              <li>Data erasure</li>
            </ul>
            <p className="text-gray-300 leading-relaxed">
              Requests shall be made in writing/email to:{' '}
              <a href="mailto:contact@algouniversity.com" className="text-primary hover:underline">
                contact@algouniversity.com
              </a>
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">DISCLOSURE</h2>
            <p className="text-gray-300 leading-relaxed mb-4">
              We may share the information that we collect about you, including your personal information, in the
              following circumstances:
            </p>
            <ul className="list-disc list-inside text-gray-300 space-y-2">
              <li>To comply with legal processes or governmental authority requirements</li>
              <li>To protect our rights or property</li>
              <li>With third-party service providers for business operations</li>
              <li>To prevent unauthorized transactions or illegal activities</li>
            </ul>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">MARKETING</h2>
            <p className="text-gray-300 leading-relaxed">
              We may send periodic promotional or informational emails to you. You may opt-out of such communications
              by following the opt-out instructions contained in the email. Please note that it may take up to 10
              business days for us to process opt-out requests.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">BREACH REPORTING</h2>
            <p className="text-gray-300 leading-relaxed">
              Any individual who suspects that a personal data breach has occurred must immediately notify AlgoUniversity
              at{' '}
              <a href="mailto:contact@algouniversity.com" className="text-primary hover:underline">
                contact@algouniversity.com
              </a>{' '}
              by providing a description of what occurred.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">PRIVACY POLICY UPDATES</h2>
            <p className="text-gray-300 leading-relaxed">
              This policy is current as of the effective date set forth above. AlgoUniversity may, in its sole and
              absolute discretion, change this policy from time to time by updating this document. Your continued use
              of this website will be subject to the terms of the then-current policy.
            </p>
          </section>

          <section className="mb-10">
            <h2 className="text-2xl font-bold text-white mb-4">GRIEVANCES</h2>
            <p className="text-gray-300 leading-relaxed">
              If you have any questions or comments about the Privacy Policy, please contact us at{' '}
              <a href="mailto:contact@algouniversity.com" className="text-primary hover:underline">
                contact@algouniversity.com
              </a>
              . Your use of the Website and/or Services and any personal information you provide on the Website
              remains subject to the terms of this Policy.
            </p>
          </section>
        </div>
      </div>

      {/* Back to Home */}
      <div className="max-w-4xl mx-auto px-6 pb-12">
        <Link to="/" className="text-primary hover:underline">
          ← Back to Home
        </Link>
      </div>
    </div>
  );
}
