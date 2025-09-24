import streamlit as st
import json
import zipfile
import io
from datetime import datetime, timedelta
import pandas as pd
from package.get_token import get_token
from package.recordings import search_recordings, download_recording_file

# 页面配置
st.set_page_config(
    page_title="录音管理 - 查询 | 回放 | 下载 | 导出",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'token' not in st.session_state:
    st.session_state.token = None
if 'search_results' not in st.session_state:
    st.session_state.search_results = None
if 'selected_recordings' not in st.session_state:
    st.session_state.selected_recordings = []

def login_page():
    """登录页面"""
    st.title("🎵 【录音管理】 查询 | 回放 | 下载 | 导出")
    st.markdown("---")
    
    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            st.subheader("用户登录")
            
            with st.form("login_form"):
                hostname = st.text_input("服务器地址", value="shared-wfe.verint.live", placeholder="请输入服务器地址")
                username = st.text_input("用户名", value="Johnny.Tao@vcorp.live", placeholder="请输入用户名")
                password = st.text_input("密码", value="19810611", type="password", placeholder="请输入密码")
                
                submitted = st.form_submit_button("登录", use_container_width=True)
                
                if submitted:
                    if hostname and username and password:
                        try:
                            with st.spinner("正在验证登录信息..."):
                                # 获取token验证登录
                                token = get_token(hostname=hostname, username=username, password=password)
                                st.session_state.authenticated = True
                                st.session_state.token = token
                                st.session_state.hostname = hostname
                                st.session_state.username = username
                                st.session_state.password = password
                                st.success("登录成功！")
                                st.rerun()
                        except Exception as e:
                            st.error(f"登录失败: {str(e)}")
                    else:
                        st.error("请填写所有必填字段")

def get_fresh_token():
    """获取新的token"""
    try:
        token = get_token(
            hostname=st.session_state.hostname,
            username=st.session_state.username,
            password=st.session_state.password
        )
        st.session_state.token = token
        return token
    except Exception as e:
        st.error(f"获取token失败: {str(e)}")
        return None

def logout():
    """登出功能"""
    for key in ['authenticated', 'token', 'hostname', 'username', 'password', 'search_results', 'selected_recordings']:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()

def format_duration(duration_str):
    """格式化录音时长"""
    try:
        # 假设duration是秒数或者时间格式
        if isinstance(duration_str, (int, float)):
            minutes, seconds = divmod(int(duration_str), 60)
            hours, minutes = divmod(minutes, 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return str(duration_str)
    except Exception as e:
        print(f"格式化时长错误: {e}")
        return str(duration_str)

def format_datetime(datetime_str):
    """格式化日期时间"""
    try:
        if isinstance(datetime_str, str):
            # 尝试解析不同的日期格式
            for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S']:
                try:
                    dt = datetime.strptime(datetime_str, fmt)
                    return dt.strftime('%Y-%m-%d %H:%M:%S')
                except ValueError:
                    continue
        return str(datetime_str)
    except Exception as e:
        print(f"格式化日期时间错误: {e}")
        return str(datetime_str)

def search_page():
    """搜索页面"""
    st.title("🔍 录音搜索")
    
    # 侧边栏 - 搜索条件
    with st.sidebar:
        st.subheader("搜索条件")
        
        # 时间范围选择
        date_range = st.date_input(
            "选择日期范围",
            value=(datetime.now().date() - timedelta(days=1), datetime.now().date()),
            max_value=datetime.now().date()
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
            
            col1, col2 = st.columns(2)
            with col1:
                start_time = st.time_input("开始时间", value=datetime.strptime("00:00", "%H:%M").time())
            with col2:
                end_time = st.time_input("结束时间", value=datetime.strptime("23:59", "%H:%M").time())
            
            # 组合日期和时间
            begin_datetime = datetime.combine(start_date, start_time)
            end_datetime = datetime.combine(end_date, end_time)
            
            begin_period = begin_datetime.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            end_period = end_datetime.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            
            if st.button("🔍 搜索录音", use_container_width=True):
                try:
                    with st.spinner("正在搜索录音..."):
                        # 获取新token
                        token = get_fresh_token()
                        if token:
                            results = search_recordings(
                                token=token,
                                hostname=st.session_state.hostname,
                                beginPeriod=begin_period,
                                endPeriod=end_period
                            )
                            st.session_state.search_results = results
                            st.success(f"搜索完成，找到 {len(results.get('Sessions', []))} 条录音记录")
                except Exception as e:
                    st.error(f"搜索失败: {str(e)}")
        
        # 侧边栏底部 - 用户信息
        st.markdown("---")
        st.markdown(f"**欢迎, {st.session_state.username}**")
        st.markdown(f"**服务器:** {st.session_state.hostname}")
        
        if st.button("🔄 刷新Token", use_container_width=True):
            token = get_fresh_token()
            if token:
                st.success("Token已刷新")

        if st.button("🚪 登出", use_container_width=True):
            logout()
    
    # 主区域 - 搜索结果
    if st.session_state.search_results:
        sessions = st.session_state.search_results.get('Sessions', [])
        
        if sessions:
            st.subheader(f"搜索结果 ({len(sessions)} 条记录)")
            
            # 准备表格数据
            table_data = []
            for i, session in enumerate(sessions):
                table_data.append({
                    "选择": False,
                    "序号": i + 1,
                    "开始时间": format_datetime(session.get('AUDIO_START_TIME', '')),
                    "录音时长": format_duration(session.get('duration', '')),
                    "来电号码": session.get('ani', ''),
                    "被叫号码": session.get('dnis', ''),
                    "分机号": session.get('extension', ''),
                    "Transaction ID": session.get('transaction_id', '')
                })
            
            # 显示数据表格
            df = pd.DataFrame(table_data)
            
            # 使用data_editor来允许选择
            edited_df = st.data_editor(
                df,
                column_config={
                    "选择": st.column_config.CheckboxColumn(
                        "选择",
                        help="选择要操作的录音",
                        default=False,
                    ),
                    "Transaction ID": st.column_config.TextColumn(
                        "Transaction ID",
                        help="录音的唯一标识符",
                        width="medium",
                    )
                },
                disabled=["序号", "开始时间", "录音时长", "来电号码", "被叫号码", "分机号", "Transaction ID"],
                hide_index=True,
                use_container_width=True
            )
            
            # 更新选中的录音
            selected_indices = edited_df[edited_df["选择"]].index.tolist()
            st.session_state.selected_recordings = [sessions[i] for i in selected_indices]
            
            # 操作按钮
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if st.button("🎵 播放选中录音", disabled=len(st.session_state.selected_recordings) != 1):
                    if len(st.session_state.selected_recordings) == 1:
                        st.session_state.current_page = "replay"
                        st.rerun()
            
            with col2:
                if st.button("📥 下载选中录音", disabled=len(st.session_state.selected_recordings) != 1):
                    if len(st.session_state.selected_recordings) == 1:
                        download_single_recording(st.session_state.selected_recordings[0])

            with col3:
                if st.button("📦 导出选中录音", disabled=len(st.session_state.selected_recordings) == 0):
                    export_selected_recordings(st.session_state.selected_recordings)

            with col4:
                if st.button("📦 导出所有录音", disabled=len(sessions) == 0):
                    export_all_recordings(sessions)
        else:
            st.info("未找到符合条件的录音记录")
    else:
        st.info("请在左侧设置搜索条件并点击搜索按钮")

def download_single_recording(session):
    """下载单个录音"""
    try:
        transaction_id = session.get('transaction_id')
        if not transaction_id:
            st.error("无法获取录音ID")
            return
        
        with st.spinner(f"正在下载录音 {transaction_id}..."):
            # 获取新token
            token = get_fresh_token()
            if not token:
                return
            
            # 下载录音文件
            try:
                recording_bytes = download_recording_file(
                    token=token,
                    transaction_id=transaction_id,
                    hostname=st.session_state.hostname
                )
            except Exception as download_error:
                st.error(f"录音文件下载失败: {str(download_error)}")
                st.warning("可能原因：录音文件不存在、网络连接问题或服务器错误")
                return
            
            # 创建元数据JSON
            metadata = {
                "transaction_id": transaction_id,
                "session_data": session,
                "download_time": datetime.now().isoformat()
            }
            
            # 提供下载链接
            col1, col2 = st.columns(2)
            
            with col1:
                st.download_button(
                    label="📥 下载录音文件 (MP4)",
                    data=recording_bytes,
                    file_name=f"{transaction_id}.mp4",
                    mime="video/mp4"
                )
            
            with col2:
                st.download_button(
                    label="📄 下载元数据 (JSON)",
                    data=json.dumps(metadata, ensure_ascii=False, indent=2),
                    file_name=f"{transaction_id}.json",
                    mime="application/json"
                )
            
            st.success("录音下载准备完成！")
            
    except Exception as e:
        st.error(f"下载失败: {str(e)}")

def export_selected_recordings(selected_sessions):
    """导出选中的录音"""
    try:
        if not selected_sessions:
            st.error("请先选择要导出的录音")
            return
        
        with st.spinner(f"正在导出 {len(selected_sessions)} 个录音..."):
            # 获取新token
            token = get_fresh_token()
            if not token:
                return
            
            # 创建ZIP文件
            zip_buffer = io.BytesIO()
            
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for session in selected_sessions:
                    transaction_id = session.get('transaction_id')
                    if not transaction_id:
                        continue
                    
                    try:
                        # 下载录音文件
                        try:
                            recording_bytes = download_recording_file(
                                token=token,
                                transaction_id=transaction_id,
                                hostname=st.session_state.hostname
                            )
                            # 添加录音文件到ZIP
                            zip_file.writestr(f"{transaction_id}.mp4", recording_bytes)
                        except Exception as download_error:
                            st.warning(f"录音文件 {transaction_id} 下载失败: {str(download_error)}，但仍会导出元数据")
                        
                        # 创建并添加元数据（即使录音文件下载失败也要导出）
                        metadata = {
                            "transaction_id": transaction_id,
                            "session_data": session,
                            "export_time": datetime.now().isoformat()
                        }
                        zip_file.writestr(
                            f"{transaction_id}.json",
                            json.dumps(metadata, ensure_ascii=False, indent=2)
                        )
                        
                    except Exception as e:
                        st.warning(f"录音 {transaction_id} 处理失败: {str(e)}")
                        continue
            
            zip_buffer.seek(0)
            
            # 提供下载
            st.download_button(
                label="📦 下载导出文件",
                data=zip_buffer.getvalue(),
                file_name=f"selected_recordings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip"
            )
            
            st.success(f"成功导出 {len(selected_sessions)} 个录音！")
            
    except Exception as e:
        st.error(f"导出失败: {str(e)}")

def export_all_recordings(sessions):
    """导出所有录音"""
    try:
        if not sessions:
            st.error("没有可导出的录音")
            return
        
        with st.spinner(f"正在导出所有 {len(sessions)} 个录音..."):
            # 获取新token
            token = get_fresh_token()
            if not token:
                return
            
            # 创建ZIP文件
            zip_buffer = io.BytesIO()
            
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                success_count = 0
                
                for session in sessions:
                    transaction_id = session.get('transaction_id')
                    if not transaction_id:
                        continue
                    
                    try:
                        # 下载录音文件
                        try:
                            recording_bytes = download_recording_file(
                                token=token,
                                transaction_id=transaction_id,
                                hostname=st.session_state.hostname
                            )
                            # 添加录音文件到ZIP
                            zip_file.writestr(f"{transaction_id}.mp4", recording_bytes)
                        except Exception as download_error:
                            st.warning(f"录音文件 {transaction_id} 下载失败: {str(download_error)}，但仍会导出元数据")
                        
                        # 创建并添加元数据（即使录音文件下载失败也要导出）
                        metadata = {
                            "transaction_id": transaction_id,
                            "session_data": session,
                            "export_time": datetime.now().isoformat()
                        }
                        zip_file.writestr(
                            f"{transaction_id}.json",
                            json.dumps(metadata, ensure_ascii=False, indent=2)
                        )
                        
                        success_count += 1
                        
                    except Exception as e:
                        st.warning(f"录音 {transaction_id} 处理失败: {str(e)}")
                        continue
            
            zip_buffer.seek(0)
            
            # 提供下载
            st.download_button(
                label="📦 下载所有录音",
                data=zip_buffer.getvalue(),
                file_name=f"all_recordings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                mime="application/zip"
            )
            
            st.success(f"成功导出 {success_count}/{len(sessions)} 个录音！")
            
    except Exception as e:
        st.error(f"导出失败: {str(e)}")

def replay_page():
    """播放页面"""
    st.title("🎵 录音播放")
    
    # 侧边栏 - 用户信息
    with st.sidebar:
        st.markdown("---")
        st.markdown(f"**欢迎, {st.session_state.username}**")
        st.markdown(f"**服务器:** {st.session_state.hostname}")
        
        if st.button("🔄 刷新Token", use_container_width=True):
            token = get_fresh_token()
            if token:
                st.success("Token已刷新")

        if st.button("🚪 登出", use_container_width=True):
            logout()
    
    if st.session_state.selected_recordings and len(st.session_state.selected_recordings) == 1:
        session = st.session_state.selected_recordings[0]
        transaction_id = session.get('transaction_id')
        
        st.subheader(f"录音信息 - {transaction_id}")
        
        # 显示录音详细信息
        col1, col2 = st.columns(2)
        
        with col1:
            st.info(f"**开始时间:** {format_datetime(session.get('AUDIO_START_TIME', ''))}")
            st.info(f"**录音时长:** {format_duration(session.get('duration', ''))}")
            st.info(f"**来电号码:** {session.get('ani', '')}")
        
        with col2:
            st.info(f"**被叫号码:** {session.get('dnis', '')}")
            st.info(f"**分机号:** {session.get('extension', '')}")
            st.info(f"**Transaction ID:** {transaction_id}")
        
        # 下载并播放录音
        try:
            with st.spinner("请稍后..."):
                # 获取新token
                token = get_fresh_token()
                if token:
                    try:
                        recording_bytes = download_recording_file(
                            token=token,
                            transaction_id=transaction_id,
                            hostname=st.session_state.hostname
                        )
                        
                        # 显示音频播放器
                        st.audio(recording_bytes, format="audio/mp4")
                        
                        # 创建元数据JSON
                        metadata = {
                            "transaction_id": transaction_id,
                            "session_data": session,
                            "download_time": datetime.now().isoformat()
                        }
                        
                        # 提供下载选项
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.download_button(
                                label="📥 下载录音文件 (MP4)",
                                data=recording_bytes,
                                file_name=f"{transaction_id}.mp4",
                                mime="video/mp4"
                            )
                        
                        with col2:
                            st.download_button(
                                label="📄 下载元数据 (JSON)",
                                data=json.dumps(metadata, ensure_ascii=False, indent=2),
                                file_name=f"{transaction_id}.json",
                                mime="application/json"
                            )
                    except Exception as download_error:
                        st.error(f"录音文件加载失败: {str(download_error)}")
                        st.warning("可能原因：录音文件不存在、网络连接问题或服务器错误")
                        st.info("您仍可以查看录音的详细信息")
        
        except Exception as e:
            st.error(f"加载录音失败: {str(e)}")
        
        if st.button("← 返回搜索"):
            st.session_state.current_page = "search"
            st.rerun()
    
    else:
        st.error("请先选择一个录音进行播放")
        if st.button("← 返回搜索"):
            st.session_state.current_page = "search"
            st.rerun()

def main():
    """主函数"""
    # 检查登录状态
    if not st.session_state.authenticated:
        login_page()
        return
    
    # 页面路由
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "search"
    
    if st.session_state.current_page == "search":
        search_page()
    elif st.session_state.current_page == "replay":
        replay_page()

if __name__ == "__main__":
    main()