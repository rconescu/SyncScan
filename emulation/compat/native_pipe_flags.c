/* Actual Qt5.6.3 qcore_unix qt_safe_pipe calls corroborate native command2
 * F_SETFD with value1, command3 F_GETFL, command4 F_SETFL with O_NONBLOCK128.
 * Explicit translation avoids the colliding private numeric ABI. Only local
 * live pipes are accepted. No native file, lock, dup or general fcntl claim.
 */
static int ss_native_pipe_fcntl(int fd,int command,...){int value=0;va_list a;
 if(command==3)return ss_pipe_fcntl(fd,SS_F_GETFL,0);
 if(command==2||command==4){va_start(a,command);value=va_arg(a,int);va_end(a);return ss_pipe_fcntl(fd,command==2?SS_F_SETFD:SS_F_SETFL,value);}
 return ss_pipe_error(48);
}
