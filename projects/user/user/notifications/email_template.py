def add_email_signature(html_body):

    signature_image_url = 'https://seguimiento-cms-prod.s3.us-west-2.amazonaws.com/uploads/filer_public/90/45/9045b3f4-9811-4acb-a984-22d92fcfe336/std_vertical_bn.png'

    html_response = f'''
    <div style="border: 1px solid #ddd; border-radius: 8px; 
                padding: 16px; max-width: 100%; font-family: Arial, 
                sans-serif; color: #333;">
        {html_body}
        <p>
            <span style="color: rgb(0, 0, 0);">
                <strong>Red de Gobierno Digital</strong><br>
                Secretaría de Gobierno Digital, Ministerio de Hacienda<br>
                Si tienes dudas, ingresa un ticket a la 
                <a href="https://gobdigitalcl.freshdesk.com/support/home" target="_blank">
                    Mesa de servicios
                </a>.
            </span>
        </p>
        <p>
            <a href="https://seguimiento.devel.digital.gob.cl/" target="_blank">
                <img src="{signature_image_url}" height="100px" border-radius: 4px;">
            </a>
        </p>
    </div>
    '''
    return html_response



'''def add_email_signature(html_body):
    signature_image_url = 'https://seguimiento-cms-prod.s3.us-west-2.amazonaws.com/uploads/filer_public/20/17/20170303-7220-47ab-9f06-e95bd029522b/logoconfrente-std.png'

    html_response = f'<div style="border: 1px solid #ddd; border-radius: 8px; ' \
                    f'padding: 16px; max-width: 100%; font-family: Arial, ' \
                    f'sans-serif; color: #333;"> {html_body} ' \
                    f'<p><span style="color: rgb(0, 0, 0);">Equipo de Seguimiento ' \
                    f'<br>Secretaría de Gobierno Digital<br>' \
                    f'Ministerio de Hacienda<br>' \
                    f'</span></p><p><a href="https://seguimiento.devel.digital.gob.cl/" target="_blank" >' \
                    f'<img src={signature_image_url} height="100px" style="background:#0a3f75"></a></p><div>'

    return html_response'''