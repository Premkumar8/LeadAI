import { LegalShell, Section } from "../legal";

export default function TermsPage() {
  return (
    <LegalShell title="Terms of Use">
      <Section heading="1. Who may use this system">
        <p>This customer relationship system (the "Service") is provided by [Company legal name] ("we") to authorised staff of Swamy Jewellery only. Accounts are created by an administrator. Public sign-up is not available.</p>
      </Section>
      <Section heading="2. Accounts and security">
        <p>You must keep your login details private and must not share your account. Tell an administrator immediately if you think your account has been used by someone else. Administrators may change your role or disable your access at any time.</p>
      </Section>
      <Section heading="3. Acceptable use">
        <p>Use the Service only for authorised sales, telecalling and customer-service work for Swamy Jewellery. Do not export, copy or share customer information outside the business, and do not use it for unsolicited messages that break applicable law or the customer's stated preferences.</p>
      </Section>
      <Section heading="4. Customer data">
        <p>Customer records belong to Swamy Jewellery. You are responsible for keeping them accurate and for following the Privacy Notice when you handle them.</p>
      </Section>
      <Section heading="5. Availability and changes">
        <p>We work to keep the Service available but do not guarantee uninterrupted access. We may change the Service, and we will update these terms when we make material changes.</p>
      </Section>
      <Section heading="6. Liability and governing law">
        <p>[Limitation of liability wording to be supplied by counsel.] These terms are governed by the laws of [Italy / India — to be confirmed], and disputes are subject to the courts of [location].</p>
      </Section>
      <Section heading="7. Contact">
        <p>Questions about these terms: [contact email].</p>
      </Section>
    </LegalShell>
  );
}
