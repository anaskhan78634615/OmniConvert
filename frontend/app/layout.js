import './style.css';
export const metadata={title:'OmniConvert',description:'Free image and PDF tools',manifest:'/manifest.json',icons:{icon:'/icon-192.png',apple:'/apple-touch-icon.png'},appleWebApp:{capable:true,statusBarStyle:'default',title:'OmniConvert'}};
export const viewport={themeColor:'#101427',width:'device-width',initialScale:1};
export default function Layout({children}){return <html lang="en"><body>{children}</body></html>}
