<template>
  <div class="list">
    <!-- 搜索框 -->
    <t-input class="list-search" v-model="state.search" :placeholder="$t('common.editView.searchSpeaker')"
      @change="action.searchList">
      <template #prefix-icon>
        <SearchIcon />
      </template>
    </t-input>
    <div class="list-box noscrollbar">
      <div class="list-box__item" v-for="speaker in state.speakerList" :speaker-id="speaker.id" :key="speaker.id"
        @click="action.selectSpeaker(speaker)" :class="{ '--active': select.speaker?.id == speaker.id }">
        <t-avatar class="avatar" :alt="speaker.name">{{ speaker.name.slice(0, 1) }}</t-avatar>
        <div class="name" :title="speaker.name">{{ speaker.name }}</div>
        <t-image class="btn" v-if="state.playingId !== speaker.id" :src="PlayIcon"
          @click="action.handlePlay(speaker)" />
        <t-image class="btn" v-else :src="PauseIcon" @click="action.handlePlay(speaker)" />
      </div>
    </div>
  </div>

</template>
<script setup>
import { reactive, onUnmounted, watchEffect } from 'vue'
import { SearchIcon } from 'tdesign-icons-vue-next'
import PlayIcon from '@/assets/images/icons/icon-play.png'
import PauseIcon from '@/assets/images/icons/icon-pause.png'
import { modelPage, elevenLabsVoices } from '@/api'
import { MessagePlugin } from 'tdesign-vue-next'

const select = defineModel({})

const AUDIO_STATUS = {
  UNPLAY: 0,
  PLAYING: 1,
  PLAYED: 2,
}

onUnmounted(() => {
  action.stopAudio()
})

const audio = new Audio()

audio.addEventListener('ended', () => {
  action.stopAudio()
})

const props = defineProps({
  popupVisible: {
    type: Boolean,
    default: false
  }
})

const state = reactive({
  search: '',
  playingId: '',
  status: AUDIO_STATUS.UNPLAY,
  speakerList: []
})


const emit = defineEmits(['onSelect'])

const action = {
  init() {
    watchEffect(async () => {
      if (props.popupVisible) {
        await action.searchList()
        setTimeout(action.scrollToSelectSpeaker);
      } else {
        action.stopAudio()
      }
    })
  },
  async searchList() {
    try {
      const result = await modelPage({
        name: state.search,
        page: 1,
        pageSize: 100
      })
      const internalVoices = (result.list || []).map(v => ({ ...v, is_external: false }))
      
      let externalVoices = []
      try {
        const elResult = await elevenLabsVoices()
        externalVoices = (elResult || []).map(v => ({
          id: v.id,
          name: v.name,
          voice_id: v.id,
          is_external: true,
          audio_path: v.preview_url
        })).filter(v => !state.search || v.name.toLowerCase().includes(state.search.toLowerCase()))
      } catch (elErr) {
        console.error('Failed to fetch ElevenLabs voices', elErr)
      }

      state.speakerList = [...internalVoices, ...externalVoices]
    } catch (err) {
      console.error('Failed to query speaker list', err)
      state.speakerList = []
    }
  },
  // 选中的音色滚动到中间
  scrollToSelectSpeaker() {
    const speakerId = select.value.speaker?.id
    if (speakerId) {
      const target = document.querySelector(`div[speaker-id="${speakerId}"]`)
      target?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  },
  selectSpeaker(speaker) {
    select.value.speaker = speaker
    emit('onSelect', speaker)
  },

  stopAudio() {
    audio.pause()
    audio.currentTime = 0
    state.playingId = ''
  },
  playAudio(speaker) {
    audio.src = speaker.audio_path
    state.playingId = speaker.id
    audio.play()
  },

  handlePlay(speaker) {
    action.selectSpeaker(speaker)
    if (!speaker.audio_path) {
      MessagePlugin.error(`Audio link not found for ${speaker.name}`)
      return
    }
    if (state.playingId === speaker.id) {
      action.stopAudio()
    } else {
      action.playAudio(speaker)
    }
  },
}

action.init()

</script>

<style lang="less" scoped>
.list {
  display: flex;
  flex-direction: column;
  overflow: hidden;

  &-search {
    flex: none;
    padding: 16px 12px;
    --td-bg-color-specialcomponent: #1d1e20;
    --td-text-color-primary: #ffffff;
    --td-text-color-placeholder: rgba(255, 255, 255, 0.6);

    :deep(.t-input) {
      border-color: rgba(255, 255, 255, 0.6);
    }

    :deep(.t-input--focused) {
      box-shadow: none;
    }
  }

  &-box {
    flex: 1;
    overflow: auto;
    padding: 0 12px;
  }

  &-box__item {
    width: 100%;
    height: 72px;
    background: #27292D;
    margin-bottom: 12px;
    border-radius: 4px 4px 4px 4px;
    border: 1px solid transparent;
    padding: 0px 20px;
    display: flex;
    align-items: center;
    gap: 8px;

    &.--active {
      border: 1px solid var(--td-brand-color);
    }

    &:last-of-type {
      margin-bottom: 21px;
    }

    .avatar {
      flex: none;
      width: 40px;
      height: 40px;
    }

    .name {
      font-weight: 500;
      font-size: 14px;
      color: #FFFFFF;
      line-height: 22px;
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
      /* 限制在两行 */
      overflow: hidden;
      /* 隐藏溢出的内容 */
      text-overflow: ellipsis;
      /* 溢出时显示省略号 */
    }

    .btn {
      flex: none;
      margin-left: auto;
      cursor: pointer;
      width: 28px;
      height: 28px;
      background: transparent;
    }
  }
}
</style>
