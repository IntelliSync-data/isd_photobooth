/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, xml } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class ApiReferenceAction extends Component {
    static template = xml`
        <div class="o_action container-fluid py-4 h-100 overflow-auto">
            <div class="row">
                <div class="col-12">
                    <h2 class="mb-4">PhotoBooth API Reference</h2>
                    <p class="text-muted mb-4">
                        The desktop app uses the Photo App API. The first version below still works, with the
                        <code>x-api-token</code> header equal to the booth code.
                    </p>

                    <!-- API of the photo app (WPF) -->
                    <div class="card mb-4">
                        <div class="card-header bg-primary text-white">
                            <h4 class="mb-0">Photo App API</h4>
                        </div>
                        <div class="card-body">
                            <p class="mb-0">
                                Same addresses and answers as PJ_PhotoApp: write the address of this Odoo in
                                <code>config/server.txt</code> next to the desktop app (branch feat/odoo-api), then type the code of the booth in the app.
                                The app sends the token it got from <code>setup_photoapp</code> in the <code>Authorization</code>
                                header, without "Bearer". To move a booth to another machine, use "Allow Reinstall" on its form.
                            </p>
                        </div>
                        <div class="card-body p-0">
                            <table class="table table-striped table-hover mb-0">
                                <thead>
                                    <tr>
                                        <th style="width:100px">Method</th>
                                        <th style="width:420px">Endpoint</th>
                                        <th>Description</th>
                                        <th style="width:120px">Auth</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/setup_photoapp</code></td>
                                        <td>Install the booth on this machine. Body: <code>{"code"}</code>. Returns the configuration and <code>access_token</code>, only once</td>
                                        <td><span class="badge text-bg-secondary">Public</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/apps/check_version?version=x.x.x</code></td>
                                        <td>Newest version of the app and its package</td>
                                        <td><span class="badge text-bg-secondary">Public</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/apps/{id}/info</code></td>
                                        <td>Configuration of the booth, payment methods, pictures</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/apps/{id}/layouts</code></td>
                                        <td>Layouts in the order of the booth, with backgrounds and themes</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/apps/layouts_system</code></td>
                                        <td>Print configs: the layout templates and those of this booth</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/ping</code></td>
                                        <td>Hardware status. <code>printer_paper_count</code> is added to the sheets printed</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps_status/{id}/reset_printer/</code></td>
                                        <td>Paper was refilled: the count goes back to 0</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/apps/{id}/check_promo_code?code=XXX</code></td>
                                        <td>Check a promo code without using it</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/payments/calc</code></td>
                                        <td>Price, with or without a promo code</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/payments/create</code></td>
                                        <td>Create a draft transaction and get the link of its QR code</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/payments/pre_confirm</code></td>
                                        <td>Apply a promo code to the transaction</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/payments/confirm</code></td>
                                        <td>Add the money received. Called once per bill</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/apps/{id}/payments/{payment_id}/media_upload</code></td>
                                        <td>Upload the photos and video, kept 3 days. Multipart: <code>images</code>, <code>video</code>. Needs S3</td>
                                        <td><span class="badge text-bg-warning">Authorization</span></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <!-- Booth App API -->
                    <div class="card mb-4">
                        <div class="card-header bg-primary text-white">
                            <h4 class="mb-0">Booth API (first version)</h4>
                        </div>
                        <div class="card-body p-0">
                            <table class="table table-striped table-hover mb-0">
                                <thead>
                                    <tr>
                                        <th style="width:100px">Method</th>
                                        <th style="width:420px">Endpoint</th>
                                        <th>Description</th>
                                        <th style="width:120px">Auth</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/setup</code></td>
                                        <td>Register a new booth. Body: <code>{"name", "group_code"}</code></td>
                                        <td><span class="badge text-bg-secondary">Public</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/photobooth/check_version?version=x.x.x</code></td>
                                        <td>Check if app version is latest. Returns latest version, package_url, notes</td>
                                        <td><span class="badge text-bg-secondary">Public</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/ping</code></td>
                                        <td>Health check + send hardware status (printer, camera, bill_acceptor)</td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/info</code></td>
                                        <td>Get booth config: payment methods, media types, layouts, themes</td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/layouts</code></td>
                                        <td>Get all layouts for booth with backgrounds and themes</td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/photobooth/layouts_system</code></td>
                                        <td>Get all layout system types with print dimensions and photo positions</td>
                                        <td><span class="badge text-bg-secondary">Public</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-info">GET</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/check_promo_code?code=XXX</code></td>
                                        <td>Validate promo code. Returns valid, discount info</td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <!-- Payment Flow API -->
                    <div class="card mb-4">
                        <div class="card-header bg-success text-white">
                            <h4 class="mb-0">Payment API (first version)</h4>
                        </div>
                        <div class="card-body p-0">
                            <table class="table table-striped table-hover mb-0">
                                <thead>
                                    <tr>
                                        <th style="width:100px">Method</th>
                                        <th style="width:420px">Endpoint</th>
                                        <th>Description</th>
                                        <th style="width:120px">Auth</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/payments/calc</code></td>
                                        <td>Calculate price. Body: <code>{"layout_id", "quantity", "promo_code"}</code></td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/payments/create</code></td>
                                        <td>Create draft transaction. Body: <code>{"layout_id", "quantity", "payment_provider"}</code></td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/payments/pre_confirm</code></td>
                                        <td>Pre-confirm with optional promo code. Body: <code>{"payment_id", "promo_code"}</code></td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/payments/confirm</code></td>
                                        <td>Confirm payment (DB lock). Body: <code>{"payment_id", "payment_provider", "real_price"}</code></td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                    <tr>
                                        <td><span class="badge text-bg-success">POST</span></td>
                                        <td><code>/api/v1/photobooth/{booth_id}/payments/{payment_id}/media_upload</code></td>
                                        <td>Upload images/video. Multipart: <code>files[]</code>. Auto-expire 3 days</td>
                                        <td><span class="badge text-bg-warning">x-api-token</span></td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <!-- Payment Flow Sequence -->
                    <div class="card mb-4">
                        <div class="card-header bg-dark text-white">
                            <h4 class="mb-0">Payment Flow Sequence</h4>
                        </div>
                        <div class="card-body">
                            <div class="d-flex align-items-center flex-wrap gap-2">
                                <span class="badge text-bg-primary p-2 fs-6">1. /payments/calc</span>
                                <i class="fa fa-arrow-right text-muted"/>
                                <span class="badge text-bg-primary p-2 fs-6">2. /payments/create</span>
                                <i class="fa fa-arrow-right text-muted"/>
                                <span class="badge text-bg-primary p-2 fs-6">3. /payments/pre_confirm</span>
                                <i class="fa fa-arrow-right text-muted"/>
                                <span class="badge text-bg-secondary p-2 fs-6">4. User pays</span>
                                <i class="fa fa-arrow-right text-muted"/>
                                <span class="badge text-bg-primary p-2 fs-6">5. /payments/confirm</span>
                                <i class="fa fa-arrow-right text-muted"/>
                                <span class="badge text-bg-primary p-2 fs-6">6. /media_upload</span>
                            </div>
                            <hr/>
                            <div>
                                <strong>payment_provider values:</strong>
                                <span class="badge text-bg-light text-dark border mx-1">cash</span>
                                <span class="badge text-bg-light text-dark border mx-1">free</span>
                                <span class="badge text-bg-light text-dark border mx-1">topup</span>
                                <span class="badge text-bg-light text-dark border mx-1">transfer</span>
                                <span class="badge text-bg-light text-dark border mx-1">fix</span>
                                <span class="badge text-bg-light text-dark border mx-1">promotion</span>
                            </div>
                            <div class="mt-2">
                                <strong>Auto-activate rules:</strong>
                                <ul class="mb-0 mt-1">
                                    <li><code>topup</code>, or nothing to pay: activate immediately</li>
                                    <li>Otherwise: activate with the first money received</li>
                                </ul>
                            </div>
                        </div>
                    </div>

                    <!-- Authentication -->
                    <div class="card mb-4">
                        <div class="card-header bg-warning">
                            <h4 class="mb-0">Authentication (first version)</h4>
                        </div>
                        <div class="card-body">
                            <p>Booth-specific endpoints require the <code>x-api-token</code> HTTP header with the booth code:</p>
                            <pre class="bg-light p-3 rounded border"><code>curl -X GET \
  https://your-odoo.com/api/v1/photobooth/123/info \
  -H "x-api-token: A1B2C3D4E5F6"</code></pre>
                            <p class="text-muted mb-0">
                                The booth code is auto-generated on creation and visible in the Photo Booth form view.
                            </p>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    `;
}

registry.category("actions").add("isd_photobooth.api_reference", ApiReferenceAction);
