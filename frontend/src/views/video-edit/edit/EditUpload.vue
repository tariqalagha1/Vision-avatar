<template>
  <div class="upload">
    <div class="upload-uploaded" v-if="select.uploaded">
      <div class="info">
        <div class="tag">{{ $t('common.editView.upload') }}</div>
        <div class="name">{{ select.uploaded.name }}</div>
      </div>
      <div class="control">
        <div class="duration">{{ select.uploaded.duration }}</div>
        <t-button class="start" size="small" @click="action.listen">{{ $t('common.editView.listen') }}</t-button>
        <img class="delete" src="@/assets/images/icons/icon-del.png" @click="action.deleteAudio"
          :title="$t('common.editView.delete')" />
      </div>
    </div>
    <div class="upload-box" v-else>
      <div class="btns">
        <t-button class="btn" theme="default" @click="action.uploadAudio" :loading="state.uploading">
          <template #icon>
            <AddIcon />
          </template>
          {{ $t('common.editView.addAudio') }}
        </t-button>
        <t-button class="btn ai-btn" theme="default" variant="outline" @click="state.showAI = true">
          <template #icon>
            <SoundIcon />
          </template>
          ElevenLabs AI
        </t-button>
      </div>
      <div class="tip">
        <img class="icon" src="@/assets/images/icons/icon-alert.png" />
        <span>{{ $t('common.editView.tip') }}</span>
      </div>
    </div>

    <!-- ElevenLabs Generator Modal -->
    <t-dialog v-model:visible="state.showAI" :header="'Generate AI Audio'" :footer="false" width="480px" destroy-on-close>
      <div class="ai-form">
        <t-textarea v-model="state.aiText" placeholder="Enter text to generate audio..." :autosize="{ minRows: 3, maxRows: 6 }" />
        <div class="voice-select">
          <span class="label">Voice:</span>
          <t-select v-model="state.aiVoiceId" placeholder="Select AI Voice" :loading="state.loadingVoices">
            <t-option v-for="voice in state.voicesList" :key="voice.id" :label="voice.name" :value="voice.id" />
          </t-select>
        </div>
        <t-button block @click="action.generateAI" :loading="state.generating">Generate & Use</t-button>
      </div>
    </t-dialog>

  </div>
</template>
<script setup>
import { reactive, onMounted } from 'vue'
import { AddIcon, SoundIcon } from 'tdesign-icons-vue-next'
import { millisecondsToTime } from '@/utils'
import { MessagePlugin } from 'tdesign-vue-next'
import { Client } from '@/client'
import { elevenLabsVoices, audition } from '@/api'

const props = defineProps({
  listener: {
    type: Object,
    default: () => ({})
  }
})

const state = reactive({
  uploading: false,
  showAI: false,
  generating: false,
  loadingVoices: false,
  aiText: '',
  aiVoiceId: 'pNInz6obpg8nEByWvOm3',
  voicesList: []
})

const select = defineModel({})

const action = {
  async fetchVoices() {
    state.loadingVoices = true
    try {
      const list = await elevenLabsVoices()
      state.voicesList = list
      if (list.length > 0) {
        state.aiVoiceId = list[0].id
      }
    } catch (err) {
      console.error('Failed to fetch ElevenLabs voices', err)
    } finally {
      state.loadingVoices = false
    }
  },
  async generateAI() {
    if (!state.aiText) {
      MessagePlugin.error('Please enter text')
      return
    }
    state.generating = true
    try {
      const blob = await audition(null, state.aiText, state.aiVoiceId)
      const audioUrl = URL.createObjectURL(blob)
      
      select.value.uploaded = {
        name: `AI generated - ${state.aiText.slice(0, 15)}...`,
        audioUrl: audioUrl,
        audioFile: blob,
        duration: 'Auto'
      }
      state.showAI = false
      state.aiText = ''
      MessagePlugin.success('AI Audio Generated!')
    } catch (err) {
      console.error(err)
      MessagePlugin.error('Generation failed')
    } finally {
      state.generating = false
    }
  },
  async uploadAudio() {
    const file = await Client.file.selectAudio()
    if (file) {
      state.uploading = true
      try {
        const info = await Client.file.getAudioInfo(file)
        if (action.check(info)) {
          const audioUrl = URL.createObjectURL(file)
          select.value.uploaded = {
            name: info.name,
            audioUrl: audioUrl,
            audioFile: file,
            duration: millisecondsToTime(info.duration * 1000)
          }
        }
      } catch (err) {
        console.error(err)
      } finally {
        state.uploading = false
      }
    }
  },
  check(audioInfo) {
    if (!audioInfo.isOK) {
      MessagePlugin.error(audioInfo.msg)
      return false
    }
    if (audioInfo.duration > 60 * 30) {
      MessagePlugin.error('Audio duration too long')
      return false
    }
    return true
  },
  deleteAudio() {
    const { audioUrl } = props.listener.current()
    if (audioUrl === select.value.uploaded?.audioUrl) {
      props.listener.close()
    }
    select.value.uploaded = null
  },
  listen() {
    if (!select.value.uploaded) return
    const { name, audioUrl, duration } = select.value.uploaded

    props.listener.listen({ name, audioUrl, duration })
  }
}

onMounted(() => {
  action.fetchVoices()
})

</script>
<style lang="less" scoped>
.upload {

  &-box {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
    --td-bg-color-secondarycontainer: transparent;
    --td-bg-color-specialcomponent: #1d1e20;
    --td-text-color-primary: #ffffff;
    --td-text-color-placeholder: rgba(255, 255, 255, 0.6);

    .btns {
      display: flex;
      gap: 12px;
    }

    .btn {
      flex: 1;
      height: 32px;
      background: #3D4045;
      border-radius: 4px;
      border: none;
      font-weight: 500;
      font-size: 12px;
      padding: 0 10px;

      &.ai-btn {
        background: transparent;
        border: 1px solid #3D4045;
        color: #fff;
      }
    }

    .tip {
      padding: 4px 8px;
      background: rgba(255, 147, 47, 0.12);
      border-radius: 4px;
      font-weight: 400;
      font-size: 10px;
      color: #FF932F;
      line-height: 16px;
      display: flex;

      .icon {
        width: 12px;
        height: 12px;
        margin: 4px 8px 0 0;
      }
    }
  }

  &-uploaded {
    color: #ffffff;
    padding: 12px;
    width: 100%;
    height: 90px;
    background: #191A1B;
    border-radius: 4px 4px 4px 4px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;

    .info {
      display: flex;
      align-items: center;
      gap: 6px;
      font-weight: 400;
      font-size: 12px;
      color: #FFFFFF;
      line-height: 20px;

      .tag {
        width: 32px;
        height: 16px;
        background: rgba(48, 156, 255, 0.1);
        border-radius: 2px 2px 2px 2px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #309CFF;
      }
    }

    .control {
      display: flex;
      align-items: center;
      gap: 12px;

      .duration {
        margin-left: 6px;
        font-weight: 400;
        font-size: 12px;
        color: rgba(255, 255, 255, 0.3);
        line-height: 14px;
      }

      .start {
        margin-left: auto;
        width: 44px;
        height: 22px;
        border-radius: 3px;
        font-size: 12px;
      }

      .delete {
        width: 14px;
        height: 14px;
        cursor: pointer;
      }
    }

  }

}

.ai-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 10px 0;

  .voice-select {
    display: flex;
    align-items: center;
    gap: 12px;

    .label {
      color: rgba(255, 255, 255, 0.6);
      font-size: 14px;
      white-space: nowrap;
      flex: none;
    }

    :deep(.t-select) {
      flex: 1;
    }
  }
}
</style>
