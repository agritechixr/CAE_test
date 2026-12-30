import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import TileArt from "@/components/TileArt";

export const metadata: Metadata = {
  title: "सहायता: AgriEngg का उपयोग कैसे करें",
  description: "अपनी परीक्षा का सिलेबस और टेस्ट कैसे खोजें: परीक्षा चुनें, पेपर (और ग्रुप) चुनें, फिर सिलेबस या टेस्ट खोलें। "
    + "टेस्ट के दौरान और बाद में क्या होता है, और फ्री टेस्ट व पैक कैसे काम करते हैं।",
  alternates: { canonical: "./", languages: { en: "/help", hi: "/help/hi" } },
};

// The same real example as the English page, so every box opens the page it describes.
const EX = "/exams/ICAR_T3_T4";
const PAPER = `${EX}/mains-paper-ii-agriculture`;
const TESTS = "/mock-tests/ICAR_T3_T4/full"; // the exam's full mocks, paper by paper, with the Mains groups

type Step = { n: number; title: string; text: string; example: string; href: string; skip?: string };
const STEPS: Step[] = [
  { n: 1, title: "अपनी परीक्षा चुनें", text: "हर परीक्षा का एक कार्ड है: ICAR PG, GATE AG, ICAR T-3/T-4, CWC, BPSC, RPSC, UPPSC, UPSSSC JE, MPESB, NSC, OICL।",
    example: "ICAR T-3/T-4", href: "/exams" },
  { n: 2, title: "अपना पेपर चुनें", text: "परीक्षा का Syllabus या Mock tests टैब खोलें, फिर पेपर चुनें: Prelims, Paper 1, Paper 2, सामान्य विषय …",
    example: "Mains (Paper II)", href: TESTS, skip: "जिस परीक्षा में एक ही पेपर है (GATE AG, ICAR PG, CWC), वहाँ यह चरण नहीं आता।" },
  { n: 3, title: "अपना ग्रुप चुनें", text: "केवल वहाँ, जहाँ पेपर हर functional group के लिए अलग होता है।",
    example: "Agriculture", href: TESTS, skip: "ग्रुप केवल ICAR T-3/T-4 Mains में हैं।" },
];

export default function HelpPageHindi() {
  return (
    <div lang="hi">
      <div className="list-head">
        <h1><Icon name="pin" size={28} className="accent" /> AgriEngg का उपयोग कैसे करें</h1>
        <p className="muted">हर परीक्षा एक ही तरह से काम करती है: परीक्षा चुनें, फिर पेपर, फिर सिलेबस पढ़ें या टेस्ट दें।
          नीचे के <span className="flow-ex-key">हरे बॉक्स</span> एक असली उदाहरण खोलते हैं:
          ICAR T-3/T-4 › Mains (Paper II) › Agriculture।</p>
        <p className="small">शॉर्टकट: मेनू में <Link href="/syllabus">Syllabus</Link> और <Link href="/mock-tests">Mock tests</Link>{" "}
          इसी रास्ते से सीधे सिलेबस या टेस्ट खोलते हैं।</p>
        <p className="small"><Link href="/help" lang="en">Read in English →</Link></p>
      </div>

      <section className="howto-flow" aria-label="सिलेबस और टेस्ट कैसे खोजें">
        {STEPS.map((s) => (
          <div key={s.n} className="flow-row">
            <div className="flow-step card">
              <span className="flow-n">{s.n}</span>
              <div>
                <h3>{s.title}</h3>
                <p className="muted small">{s.text}</p>
                {s.skip && <p className="small flow-skip">{s.skip}</p>}
              </div>
              <Link className="flow-ex" href={s.href}>{s.example} →</Link>
            </div>
            <span className="flow-arrow" aria-hidden>↓</span>
          </div>
        ))}

        <div className="flow-step card">
          <span className="flow-n">4</span>
          <div><h3>दो रास्ते</h3><p className="muted small">हर पेपर में यही दो विकल्प होते हैं।</p></div>
        </div>
        <span className="flow-arrow" aria-hidden>↓</span>
        <div className="flow-split">
          <div className="flow-branch card tone-0">
            <TileArt name="syllabus" />
            <h3><Icon name="book" size={20} className="accent" /> सिलेबस (Syllabus)</h3>
            <ul className="small">
              <li>सबसे ऊपर परीक्षा का पैटर्न: प्रश्न, अंक, समय और नेगेटिव मार्किंग</li>
              <li>हर बड़ा टॉपिक खोलने पर उसके छोटे टॉपिक दिखते हैं</li>
              <li><b>Practise this topic →</b> दबाने पर उस टॉपिक के टेस्ट खुलते हैं</li>
            </ul>
            <Link className="flow-ex" href={`${PAPER}/syllabus`}>Agriculture का सिलेबस →</Link>
          </div>
          <div className="flow-branch card tone-1">
            <TileArt name="tests" />
            <h3><Icon name="file" size={20} className="accent" /> टेस्ट (Tests)</h3>
            <ul className="small">
              <li><b>पिछले वर्षों के पेपर (PYQ)</b>: असली पेपर, सबसे नए पहले</li>
              <li><b>फुल-लेंथ मॉक टेस्ट</b>: पूरा पेपर, असली पैटर्न और समय के साथ</li>
              <li><b>चैप्टर-वाइज़ टेस्ट</b>: सिलेबस के बड़े टॉपिक के अनुसार, फिर एक-एक टॉपिक</li>
            </ul>
            <Link className="flow-ex" href={`${PAPER}/tests`}>Agriculture के टेस्ट →</Link>
          </div>
        </div>
        <p className="small muted flow-note">हर पेज के ऊपर एक रास्ता दिखता है (Exams › ICAR T-3/T-4 › Mains (Paper II) ›
          Agriculture › Tests), जिससे आप किसी भी चरण पर वापस जा सकते हैं। लॉग इन करके अपने पेपर के पेज पर
          <b> Make this my paper</b> दबाएँ: फिर वह पेपर हर डिवाइस पर Exams पेज और आपके डैशबोर्ड से सीधे खुलेगा।</p>
      </section>

      <div className="grid help-grid">
        <section className="card">
          <h2><Icon name="timer" size={20} className="accent" /> टेस्ट के दौरान</h2>
          <ul className="small">
            <li>टेस्ट <b>फुल स्क्रीन</b> में खुलता है। कॉपी करना, टेक्स्ट चुनना और राइट-क्लिक बंद रहते हैं; कोशिश करने पर ऊपर चेतावनी दिखती है।</li>
            <li><b>Esc</b> दबाने पर चेतावनी आती है और, अगर पॉज़ बचे हैं, तो टेस्ट <b>पॉज़</b> करने का विकल्प मिलता है; दोबारा शुरू करने तक घड़ी रुकी रहती है।</li>
            <li>प्रश्नों की सूची में उत्तर दिए गए, बिना उत्तर वाले और <b>review के लिए चिह्नित</b> प्रश्न दिखते हैं; किसी पर भी सीधे जा सकते हैं।</li>
            <li>GATE के टेस्ट में असली परीक्षा जैसा <b>साइंटिफिक कैलकुलेटर</b> है।</li>
            <li>जो टेस्ट हिंदी में भी हैं, उनमें ऊपर <b>English / हिन्दी</b> बटन है।</li>
            <li>जहाँ असली परीक्षा में हर सेक्शन का समय अलग होता है (CWC), वहाँ हर सेक्शन की अपनी घड़ी है और उसके खत्म होने पर अगला सेक्शन खुलता है।</li>
          </ul>
        </section>
        <section className="card">
          <h2><Icon name="chart" size={20} className="accent" /> टेस्ट के बाद</h2>
          <ul className="small">
            <li>आपका स्कोर, रैंक और परसेंटाइल तुरंत।</li>
            <li>हर प्रश्न का सही उत्तर और उसकी व्याख्या।</li>
            <li>किन विषयों में आप मज़बूत हैं और किन पर मेहनत करनी है, और आपने कितना समय लगाया।</li>
            <li>प्रश्नों को सेव करें और बाद में <Link href="/student/saved">Saved questions</Link> से फिर से अभ्यास करें।</li>
          </ul>
          <p className="small"><Link href="/sample-result">एक नमूना रिज़ल्ट रिपोर्ट देखें →</Link></p>
        </section>
        <section className="card">
          <h2><Icon name="gift" size={20} className="accent" /> फ्री टेस्ट और पैक</h2>
          <ul className="small">
            <li>हर परीक्षा में फ्री टेस्ट हैं, जिन पर <span className="chip free">Free</span> लिखा है; बस साइन इन करके दें।</li>
            <li>कई लॉक्ड टेस्ट में पहले आज़माने के लिए एक छोटा <b>फ्री डेमो</b> है।</li>
            <li>एक पैक से किसी परीक्षा के सारे टेस्ट खुल जाते हैं; उसकी कीमत और वैधता परीक्षा के Tests पेज पर दिखती है।</li>
          </ul>
          <p className="small"><Link href="/demo">फ्री टेस्ट →</Link> · <Link href="/series">टेस्ट सीरीज़ →</Link></p>
        </section>
        <section className="card">
          <h2><Icon name="message" size={20} className="accent" /> मदद चाहिए?</h2>
          <ul className="small">
            <li>पासवर्ड भूल गए? <Link href="/forgot-password">यहाँ रीसेट करें</Link>।</li>
            <li>कोई उत्तर गलत लगा? प्रश्न पर <b>Report a problem</b> दबाएँ; हम हर रिपोर्ट जाँचते हैं।</li>
            <li>कुछ और: <Link href="/contact">हमसे संपर्क करें</Link>।</li>
          </ul>
        </section>
      </div>
    </div>
  );
}
