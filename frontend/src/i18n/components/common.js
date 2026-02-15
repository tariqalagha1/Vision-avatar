/*
 * Common translations — English and Arabic (RTL).
 * Replaced Chinese with Arabic for SaaS deployment.
 */

// Arabic translations (RTL)
export const commonAr = {
  loading: 'جاري التحميل...',
  account: 'الحساب',
  videoType: 'فيديو قصير',
  menu: {
    text: 'الرئيسية'
  },
  header: {
    minimizeText: 'تصغير',
    maximizeText: 'تكبير',
    restoreText: 'استعادة',
    closeText: 'إغلاق'
  },
  tab: {
    myWorksText: 'أعمالي',
    myAvatarsText: 'شخصياتي الرقمية'
  },
  input: {
    enterNamePlaceholder: 'أدخل اسم الشخصية الرقمية',
    enterKeywordPlaceholder: 'أدخل اسم الفيديو / اسم الشخصية',
    avatarNamePlaceholder: 'أدخل اسم الشخصية',
    searchAvatarNamePlaceholder: 'بحث',
    videoContentTextPlaceholder: 'أدخل النص هنا'
  },
  banner0: {
    title: 'إنشاء فيديو',
    subTitle: 'إنتاج فيديو بالذكاء الاصطناعي',
    buttonText: 'إنشاء فيديو'
  },
  banner1: {
    title: 'تخصيص سريع',
    subTitle: 'قم بتحميل فيديو لإنشاء شخصيتك الرقمية',
    buttonText: 'تخصيص سريع'
  },
  videoList: {
    previewTitle: 'معاينة',
    downloadTitle: 'تحميل',
    makeFailedText: 'فشل',
    draftsText: 'مسودات',
    underProduction: 'جاري الإنتاج، يرجى الانتظار.',
    queuing: 'في قائمة الانتظار، يرجى الانتظار.',
    emptyText: 'ليس لديك أي أعمال فيديو بعد',
    emptyLinkRouteText: 'انقر هنا',
    emptyRightText: 'لإنشاء فيديو.'
  },
  myModelList: {
    emptyText: 'ليس لديك شخصية رقمية بعد',
    emptyLinkRouteText: 'انقر هنا',
    emptyRightText: 'لبدء إنشاء شخصية.',
    inProgressText: 'قيد التدريب',
    createVideoText: 'إنشاء فيديو',
    previewText: 'معاينة'
  },
  deleteDialog: {
    buttonTextLeft: 'إلغاء',
    buttonTextRight: 'تأكيد',
    titleH1: 'تنبيه',
    titleOk: 'تأكيد الحذف؟',
    titleText: 'لا يمكن استعادة البيانات بعد الحذف'
  },
  message: {
    deleteErrorText: 'فشل الحذف',
    deleteSuccessText: 'تم الحذف بنجاح',
    videoUploadError: 'فشل رفع الفيديو',
    videoLength: 'مدة الفيديو يجب أن تكون 8 ثوانٍ على الأقل',
    videoContentText: 'يرجى إدخال النص',
    selectModelsTextError: 'يرجى تخصيص أو اختيار شخصية أولاً',
    VideoTextError: 'يرجى إدخال اسم الفيديو',
    VideoCopywritingTextError: 'يرجى إدخال نص الفيديو',
    videoSynthesisTextError: 'فشل إنشاء الفيديو، يرجى المحاولة لاحقاً',
    initEditVideoPageFailed: 'فشل تهيئة صفحة تحرير الفيديو، يرجى المحاولة لاحقاً'
  },
  modelCreateView: {
    headerTitle: 'تخصيص سريع',
    submitButtonText: 'إرسال',
    avatarNameText: 'اسم الشخصية',
    isUploading: 'جاري الرفع...',
    tipsText: 'انقر لرفع الفيديو المسجل',
    uploadVideoText: 'رفع فيديو',
    guideTitle: 'أمثلة',
    okRulesLi1: '1. مدة الفيديو 8 ثوانٍ على الأقل.',
    okRulesLi2: '2. يجب أن يظهر شخص واحد فقط في الفيديو.',
    okRulesLi3: '3. يجب أن تكون ملامح الوجه واضحة وغير محجوبة.',
    okRulesLi4: '4. الدقة 720p على الأقل؛ صيغة الفيديو MP4/MOV.',
    okRulesLi5: '5. سيتم استنساخ صورتك وصوتك من الفيديو.',
    guideErrorTitle: 'أمثلة خاطئة',
    faceMore: 'وجوه متعددة',
    faceBig: 'وجه قريب جداً',
    faceNo: 'لا يوجد وجه',
    faceHalf: 'وجه محجوب',
    videoName: 'اسم الفيديو'
  },
  selectView: {
    selectHeaderText: 'شخصياتي',
    generateButtonText: 'إنشاء شخصية',
    modalFinishedObj: {
      text1: 'يرجى الانتقال إلى',
      text2: '"الرئيسية - شخصياتي"',
      text3: 'للاطلاع على النتائج',
      rightBtnText: 'إنشاء آخر',
      progressBtnText: 'عرض التقدم',
      okBtnText: 'حسناً',
      videoOKText: 'تم إرسال الفيديو!',
      prompt: 'تذكير'
    }
  },
  preview: {
    headerText: 'معاينة'
  },
  editView: {
    headerText: 'المحتوى',
    text: 'تحويل النص',
    audio: 'تحويل الصوت',
    addAudio: 'إضافة صوت',
    tip: 'يمكنك رفع ملف صوتي واحد في كل مرة؛ يدعم mp3، wav، flac، m4a، مدة التسجيل أقل من 30 دقيقة. يرجى رفع ملفات صوتية نقية، الضوضاء الخلفية ستؤثر على جودة الفيديو.',
    listen: 'استماع',
    listenError: 'فشل الاستماع',
    selectSpeakerError: 'الرجاء اختيار صوت',
    delete: 'حذف',
    upload: 'رفع',
    uploadError: 'فشل رفع الصوت',
    durationError: 'مدة الصوت لا يمكن أن تتجاوز 30 دقيقة',
    myVoice: 'أصواتي',
    selectSpeaker: 'اختيار',
    speaker: 'المتحدث',
    searchSpeaker: 'بحث عن متحدث'
  },
  headerView: {
    headerBackText: 'رجوع',
    createVideoBtnText: 'إرسال'
  },
  setting: {
    title: 'الإعدادات',
    tab: {
      userAgreementText: 'اتفاقية المستخدم',
      languageSwitchText: 'تبديل اللغة',
      openLogText: 'فتح السجل'
    },
    languageSwitch: {
      languageEnText: 'English',
      languageArText: 'العربية'
    }
  },
  auth: {
    loginText: 'تسجيل الدخول',
    logoutText: 'تسجيل الخروج',
    profileText: 'الملف الشخصي'
  }
}

// English translations
export const commonEn = {
  loading: 'Loading...',
  account: 'Account',
  videoType: 'Short Video',
  menu: {
    text: 'Home'
  },
  header: {
    minimizeText: 'Minimize',
    maximizeText: 'Maximize',
    restoreText: 'Restore',
    closeText: 'Close'
  },
  tab: {
    myWorksText: 'My Works',
    myAvatarsText: 'My Avatars'
  },
  input: {
    enterNamePlaceholder: 'Please Enter the Name',
    enterKeywordPlaceholder: 'Please Enter the keyword',
    avatarNamePlaceholder: 'Please Enter Avatar Name',
    searchAvatarNamePlaceholder: 'Search',
    videoContentTextPlaceholder: 'Please enter your text content here'
  },
  banner0: {
    title: 'Create Video',
    subTitle: 'AI Video Generator',
    buttonText: 'Create Video'
  },
  banner1: {
    title: 'Create Avatar',
    subTitle: 'Upload a video to generate your own digital avatar.',
    buttonText: 'Create Avatar'
  },
  videoList: {
    previewTitle: 'Preview',
    downloadTitle: 'Download',
    makeFailedText: 'Failed',
    draftsText: 'Drafts',
    underProduction: 'Generating, please wait for a moment.',
    queuing: 'In the queue, please wait for a moment.',
    emptyText: "You don't have any video works yet",
    emptyLinkRouteText: 'click here',
    emptyRightText: 'to Create Video.'
  },
  myModelList: {
    emptyText: "You don't have an Avatar yet",
    emptyLinkRouteText: 'click here',
    emptyRightText: 'to start making an Avatar.',
    inProgressText: 'In Progress',
    createVideoText: 'Create Video',
    previewText: 'Preview'
  },
  deleteDialog: {
    buttonTextLeft: 'Cancel',
    buttonTextRight: 'OK',
    titleH1: 'Notice',
    titleOk: 'Confirm Delete?',
    titleText: 'It cannot be recovered after deletion'
  },
  message: {
    deleteErrorText: 'Failed',
    deleteSuccessText: 'Successful',
    videoUploadError: 'Video Upload Failed',
    videoLength: 'Video length ≥ 8s',
    videoContentText: 'Please enter the text content',
    selectModelsTextError: 'Please customize or select a model first',
    VideoTextError: 'Please enter the video name',
    VideoCopywritingTextError: 'Please enter the text content',
    videoSynthesisTextError: 'Video Create failed, please try again later',
    initEditVideoPageFailed: 'Failed to initialize video editing page, please try again later'
  },
  modelCreateView: {
    headerTitle: 'Express Customization',
    submitButtonText: 'Submit',
    avatarNameText: 'Avatar Name',
    isUploading: 'Uploading...',
    tipsText: 'Click to Upload the Video',
    uploadVideoText: 'Upload Video',
    guideTitle: 'Example',
    okRulesLi1: '1. Video length ≥ 8s.',
    okRulesLi2: '2. Only one person should appear in the video.',
    okRulesLi3: '3. Facial features should be visible.',
    okRulesLi4: '4. Resolution ≥ 720p; The video format is MP4/MOV.',
    okRulesLi5: '5. It will clone both your image and voice from the video.',
    guideErrorTitle: 'Incorrect Example',
    faceMore: 'Multiple faces',
    faceBig: 'Face too close',
    faceNo: 'No face',
    faceHalf: 'Face is obscured',
    videoName: 'Video Name'
  },
  selectView: {
    selectHeaderText: 'My Avatars',
    generateButtonText: 'Create Avatar',
    modalFinishedObj: {
      text1: 'Please go to',
      text2: '"Home - My Avatars"',
      text3: 'to check the results',
      rightBtnText: 'Create again',
      progressBtnText: 'Go production progress',
      okBtnText: 'Got it',
      videoOKText: 'Your video has been submitted!',
      prompt: 'Reminder'
    }
  },
  preview: {
    headerText: 'Preview'
  },
  editView: {
    headerText: 'Content',
    text: 'Text Synthesis',
    audio: 'Audio Synthesis',
    addAudio: 'Add Audio',
    tip: 'You can upload up to 1 audio file at a time; supports mp3, wav, flac, m4a files, each recording should be less than 30 minutes. Please upload pure dry audio files, as background noise and sounds will affect the video synthesis effect.',
    listen: 'Listen',
    listenError: 'Listen failed',
    selectSpeakerError: 'Please select a voice',
    delete: 'Delete',
    upload: 'Upload',
    uploadError: 'Audio Upload Failed',
    durationError: 'Audio duration cannot exceed 30 minutes',
    myVoice: 'My',
    selectSpeaker: 'Select',
    speaker: 'Speaker',
    searchSpeaker: 'Search Speaker'
  },
  headerView: {
    headerBackText: 'Back',
    createVideoBtnText: 'Submit'
  },
  setting: {
    title: 'Settings',
    tab: {
      userAgreementText: 'User Agreement',
      languageSwitchText: 'Language Switch',
      openLogText: 'Open Log'
    },
    languageSwitch: {
      languageEnText: 'English',
      languageArText: 'العربية'
    }
  },
  auth: {
    loginText: 'Login',
    logoutText: 'Logout',
    profileText: 'Profile'
  }
}
