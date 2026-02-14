<template>
  <div class="container-content-box" v-show="modelValue">
    <div class="container">
      <img
        v-if="home.homeState.isAgree"
        src="../assets/images/common/close.svg"
        class="close"
        @click="close"
      />
      <template v-if="locale === 'ar'">
        <div class="page-title bold" style="direction: rtl; text-align: right;">التفويض والتعهد</div>
        <div ref="agreementRef" class="agreement" @scroll="scrollAgreement" style="direction: rtl; text-align: right;">
          <div class="text marg">
            حقوق الملكية الفكرية لهذا المنتج البرمجي (بما في ذلك على سبيل المثال لا الحصر البرامج والأكواد وتصميمات الواجهة والصور والصوت والفيديو والمستندات وغيرها) مملوكة لنا أو للمرخصين لنا. بدون إذن كتابي منا، لا يجوز لك نسخ أو تعديل أو نشر أو بيع أو تأجير أو إعارة أو توزيع أو إجراء هندسة عكسية أو فك تجميع هذا المنتج البرمجي بأي شكل من الأشكال.
          </div>
          <div class="text marg">
            نمنحك ترخيصاً غير حصري وغير قابل للتحويل لتثبيت واستخدام هذا المنتج البرمجي على جهازك وفقاً لتعليمات الاستخدام ذات الصلة. ومع ذلك، لا يجوز لك استخدام هذا المنتج البرمجي خارج نطاق الترخيص، ولا يجوز لك استخدامه لأغراض تجارية أو غير قانونية.
          </div>
          <div class="text">أفوض وأتعهد بموجب هذا:</div>
          <div class="text">
            1. أنا المالك الوحيد للحقوق (أو حصلت على تفويض قانوني كامل من جميع أصحاب الحقوق) للبيانات المقدمة إلى المنصة بما في ذلك النصوص والصور والفيديوهات والصوتيات وجميع المكونات الأخرى.
          </div>
          <div class="text">
            2. جميع أصحاب الحقوق المعنيين بالبيانات يوافقون على استخدامي لحسابي لاستخدام البيانات في إنتاج الصوت وإنشاء الشخصيات الرقمية وإنتاج قوالب الفيديو والأعمال المشتقة الأخرى.
          </div>
          <div class="text">
            3. جميع أصحاب الحقوق المعنيين بالبيانات قد تم إبلاغهم ووافقوا على جمع المنصة للبيانات ومعالجتها.
          </div>
          <div class="text">
            4. أضمن أن البيانات المقدمة للمنصة حقيقية وقانونية ومتوافقة وصالحة ولا تنتهك حقوق أي شخص.
          </div>
          <div class="text">
            5. السلوكيات التي أمارسها أو أنوي ممارستها عبر المنصة هي سلوكيات قانونية ومتوافقة وسليمة.
          </div>
          <div class="text">
            6. لا يجوز لي استخدام صورة أي شخصية سياسية، ولا يجوز لي استخدام صور الشخصيات بأي طريقة غير لائقة.
          </div>
          <div class="text">
            7. للمنصة الحق في مراجعة المحتوى الذي أنتجه أو أنشره.
          </div>
          <div class="text">
            8. لا يجوز لي إنتاج أو نشر أو توزيع معلومات إخبارية كاذبة باستخدام تقنيات التعلم العميق والواقع الافتراضي.
          </div>
          <div class="text">
            9. أتحمل المسؤولية الكاملة عن جميع العواقب الناتجة عن البيانات التي أقدمها والأنشطة التي أمارسها عبر المنصة.
          </div>
          <div class="text">
            10. لن تتحمل المنصة أو مالكوها أو مشغلوها أي مسؤولية عن أي أضرار غير مباشرة أو تبعية.
          </div>
          <div class="text">
            11. للمنصة الحق في وضع علامات بارزة تشير إلى التركيب العميق في المحتوى الذي أنتجه.
          </div>
          <div class="text">
            12. في حالة مخالفتي للبنود المذكورة أعلاه، يحق للمنصة إيقاف الخدمات فوراً وحذف البيانات ذات الصلة.
          </div>
          <div class="text">
            13. أنا شخص بالغ يتجاوز عمره 18 عاماً وأتمتع بالأهلية المدنية الكاملة، وأفهم تماماً معنى البنود المذكورة أعلاه وأوافق على الالتزام بها.
          </div>
          <div class="text">14. السلوكيات المحظورة</div>
          <div class="text">1) لا يجوز لك تعديل أو تكييف أو ترجمة أو إنشاء أعمال مشتقة من هذا المنتج البرمجي.</div>
          <div class="text">2) لا يجوز لك إزالة أو إخفاء أو تغيير أي إشعارات حقوق ملكية فكرية.</div>
          <div class="text">3) لا يجوز لك دمج هذا المنتج البرمجي مع برامج أخرى دون إذن كتابي صريح منا.</div>
          <div class="text">4) لا يجوز لك تجاوز أو كسر إجراءات الحماية التقنية لهذا المنتج البرمجي.</div>
          <div class="text">5) لا يجوز لك نقل ترخيص هذا المنتج البرمجي إلى أي طرف ثالث.</div>
        </div>
        <div
          v-if="!home.homeState.isAgree"
          class="agree-btn"
          @click="onAgree"
        >
          لقد قرأت وأوافق على الالتزام بهذا التعهد
        </div>
      </template>
      <template v-else>
        <div class="page-title bold">Authorization and Commitment Letter</div>
        <div ref="agreementRef" class="agreement" @scroll="scrollAgreement">
          <div class="text marg">
            The intellectual property rights of this software product (including but not limited to
            software programs, codes, interface designs, images, audio, video, documents, etc.)
            belong to _ (hereinafter referred to as "we") or its licensors. Without our written
            permission, you may not copy, modify, disseminate, sell, rent, lend, distribute, reverse
            engineer, decompile or otherwise infringe this software product in any way.
          </div>
          <div class="text marg">
            We grant you a non-exclusive, non-transferable license to install and use this software
            product on your device in accordance with the relevant instructions for use of this
            software product. However, you may not use this software product beyond the scope of the
            license, and you may not use this software product for commercial or illegal purposes.
          </div>
          <div class="text">I hereby authorize and commit:</div>
          <div class="text">
            1. I am the sole right holder (or I have obtained the lawful and complete authorization
            of all right holders including but not limited to copyright holders and other
            intellectual property right holders, portrait right holders, voice right holders,
            personal information right holders, property right holders, etc.) of the data (including
            but not limited to text, pictures, videos, audios and other forms of content, as well as
            all constituent parts contained therein including names, phone numbers, ID card numbers,
            facial shapes, facial features, body parts, character actions, clothing, makeup, voices,
            texts, lines, music, audios, visual designs, hereinafter collectively referred to as
            "Data") provided to the digital human short video platform (hereinafter referred to as
            the "Platform") (including but not limited to providing through online uploading,
            offline and other means) by me. (The Platform has the right to require me to provide
            relevant authorization documents as appropriate);
          </div>
          <div class="text">
            2. Regardless of whether the data originates from me or a third party, all right holders
            involved in the data agree that I use my account (i.e. the mobile phone number or email
            address I registered to use the Platform) to use the data for voice production, digital
            human image production, production and publishing of video templates containing
            portraits, voices of right holders and other derivative works. Any disputes over
            distribution of potential commercial value generated from the data authorization or
            other potential disputes are issues between me and the right holders involved in the
            data, which I will handle by myself and are irrelevant to the Platform.
          </div>
          <div class="text">
            3. All right holders involved in the data have been informed of and agreed to the
            Platform's collection of the data. All right holders involved in the data have been
            informed of and agreed to the data processing capabilities provided by the Platform,
            including:
          </div>
          <div class="text">
            (1) Name (if any), phone number, ID card number (if any), email address, used for
            real-name authentication of my account.
          </div>
          <div class="text">
            (2) Training videos and facial shapes, facial features, body parts, character actions,
            clothing, makeup, voices in the training videos are used to produce digital human
            images, video template characters through operations such as digital modeling and
            editing of biometric features.
          </div>
          <div class="text">
            (3) Training audio and voices in the training audio are used to produce voices and video
            template voices through operations such as digital modeling and editing of biometric
            features.
          </div>
          <div class="text">
            4. I guarantee that the data provided to the Platform is true, legal, compliant, valid,
            does not violate public order and good morals, and does not infringe upon the legitimate
            rights and interests of any person (including but not limited to intellectual property
            rights such as copyright, personal privacy rights, personal information rights, portrait
            rights, voice rights, etc.).
          </div>
          <div class="text">
            5. The behaviors I engage or intend to engage in through the Platform are legal,
            compliant and proper behaviors. I will not use the Platform to commit any acts in
            violation of the laws, regulations and policies of the People's Republic of China,
            endangering national security and interests, damaging the image of the state, infringing
            upon social public interests, disrupting economic and social order, violating Platform
            rules (including but not limited to User Agreement, Privacy Policy), violating public
            order and good morals, or infringing upon the legitimate rights and interests of others,
            including but not limited to: concealing the fact that the content produced is deep
            synthesis; using the Platform to produce, copy, publish and disseminate false content,
            illegal and unethical content such as gambling, drugs, pornography, content that
            infringes upon the legitimate rights and interests of others, content that distorts or
            tampers with the ideology or the intent of the original author (or original character,
            original right holder), content that lowers the social reputation of the original author
            (or original character, original right holder).
          </div>
          <div class="text">
            6. I may not use any political figure's portrait, nor may I use the portraits of
            characters in materials, templates, output content, etc. (if any) in any improper ways
            that are offensive, infringing, illegal, etc. Improper ways include but are not limited
            to: (1) use in pornographic images or similar occasions; (2) imply the character is
            engaging in unethical or illegal behaviors; (3) imply the character is suffering from
            physical or mental decline, illness or other conditions; (4) use for political
            endorsements, or use for political statements; (5) use for product or service
            endorsements; (6) behaviors that lower the character's social evaluation; (7) other
            behaviors that may be offensive or derogatory to the character.
          </div>
          <div class="text">
            7. The Platform has the right to review the content I produce (or publish), but does not
            make any express or implied warranties for any content I produce (or publish), nor does
            it represent the Platform's point of view or opinion. The platform has the right to
            process infringing information or illegal and non-compliant information in accordance
            with relevant evidence and the provisions of laws and regulations such as the Civil Code
            of the People's Republic of China and the Regulations on the Protection of the Right of
            Dissemination of Information on the Internet and this clause.
          </div>
          <div class="text">
            8. I shall not produce, publish or disseminate false news information using technologies
            and applications such as deep learning and virtual reality; I shall not use the Platform
            to produce, publish or disseminate false information; When disseminating non-real audio
            and video information produced using new technologies and applications such as deep
            learning and virtual reality, I shall make prominent identifications; If I need to
            publish or disseminate content generated using the functions of this Platform, I shall
            make prominent identifications or prompts; I shall not delete or modify the
            identifications already added by the functions of this Platform on the interactive
            interface in a misleading way.
          </div>
          <div class="text">
            9. I shall bear full responsibility for all consequences caused by the data I provide,
            the activities I engage in through the Platform, the activities conducted through the
            Platform, or the activities conducted using the produced content. The owners, operators
            and affiliates of the Platform shall not bear any responsibility.
          </div>
          <div class="text">
            10. Under any circumstances, the Platform, the owners, operators and affiliates of the
            Platform shall not be liable for any indirect, consequential, punitive, incidental or
            special damages, including loss of profits suffered by me due to the use of Platform
            services (even if the Platform, owners, operators and affiliates of the Platform have
            been notified of the possibility of such loss).
          </div>
          <div class="text">
            11. The Platform has the right to make prominent identifications indicating deep
            synthesis in reasonable positions and areas of the content I produce. I shall not use
            technical means to delete, tamper with or conceal deep synthesis identifications.
          </div>
          <div class="text">
            12. If I violate the above clauses, the Platform has the right to immediately stop
            related services, delete related data (such as produced results), terminate services or
            take other reasonable measures to mitigate losses, and has the right to investigate my
            contractual and other legal liabilities, without refunding any fees I have paid, and has
            the right to require me to compensate for all losses (including but not limited to
            direct losses, indirect losses, reputation damage, attorney fees, litigation fees,
            security fees, security deposit fees, appraisal fees, investigation fees, notarization
            fees and all other expenses to safeguard rights and interests, and all expenses such as
            compensation paid by the Platform to third parties and settlement/mediation fees
            incurred by the Platform as a result).
          </div>
          <div class="text">
            If I violate the above clauses, the Platform also has the right to provide my personal
            information registered on the Platform (such as name, phone number, ID card number,
            etc.) and all data submitted to/generated by the Platform to judicial authorities or
            regulatory authorities as required.
          </div>
          <div class="text">
            13. I am an adult over 18 years old with full civil capacity, and fully understand the
            meaning of the above clauses and agree to abide by them.
          </div>
          <div class="text">14. Prohibited Conduct</div>
          <div class="text">
            1) You may not modify, adapt, translate or create derivative works of this Software
            Product in any form.
          </div>
          <div class="text">
            2) You may not remove, obscure or alter any copyright, trademark, patent or other
            intellectual property notices contained in this Software Product.
          </div>
          <div class="text">
            3) You may not merge, embed or integrate this Software Product with other software
            unless you obtain our express written permission.
          </div>
          <div class="text">
            4) You may not bypass or crack the technical protection measures of this Software
            Product by any means.
          </div>
          <div class="text">
            5) You may not transfer the license of this Software Product to any third party, nor
            allow any third party to use this Software Product.
          </div>
        </div>
        <div
          v-if="!home.homeState.isAgree"
          class="agree-btn"
          @click="onAgree"
        >
          I have read and agree
        </div>
      </template>
    </div>
  </div>
</template>
<script setup>
import { reactive, onUpdated, ref } from 'vue'
import { useHomeStore } from '@/stores/home.js'
import { saveContext } from '@/api/index.js'
import { agreementKey } from '@/utils/const.js'
import { useI18n } from 'vue-i18n'
const { locale } = useI18n()
const home = useHomeStore()
defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})
const agreementRef = ref(null)
const emit = defineEmits(['update:modelValue', 'change'])

const onAgree = () => {
  close()
}

const close = async () => {
  try {
    const res = await saveContext(agreementKey, 'true')
    if (res) {
      home.setIsAgree(true)
      home.setAgreementVisible(false)
      emit('update:modelValue', false)
    }
  } catch (error) {
    console.log(error)
  }
}
</script>
<style lang="less" scoped>
@import '../assets/agreement.less';
</style>
